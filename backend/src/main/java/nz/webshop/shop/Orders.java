package nz.webshop.shop;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.springframework.validation.annotation.Validated;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;
import static nz.webshop.shop.ShopDtos.*;

@Service
@Validated
public class Orders {
    private final JdbcTemplate db;
    public Orders(JdbcTemplate db) { this.db = db; }
    private static ResponseStatusException conflict(String message) { return new ResponseStatusException(CONFLICT,message); }
    private void lockCustomer(long customer) {
        db.queryForObject("SELECT id FROM customers WHERE id=? FOR UPDATE", Long.class, customer);
    }
    @Transactional
    public Map<String,Object> checkout(@Positive long customer, @Valid @NotNull Checkout input) {
        // Serialize a customer's submissions before looking up the idempotency key.
        lockCustomer(customer);
        var quantities = new TreeMap<Long,Integer>();
        for (var line : input.lines()) {
            if (quantities.putIfAbsent(line.productId(),line.quantity()) != null)
                throw new ResponseStatusException(BAD_REQUEST,"Duplicate product lines are not allowed.");
        }
        String hash = fingerprint(input,quantities);
        var previous = db.queryForList("SELECT id,request_hash FROM shop_orders WHERE customer_id=? AND request_key=?",customer,input.requestKey());
        if (!previous.isEmpty()) {
            if (!hash.equals(previous.getFirst().get("request_hash"))) throw conflict("This checkout key was already used for a different order.");
            return detail(((Number)previous.getFirst().get("id")).longValue(),customer,false);
        }
        var products = new ArrayList<Map<String,Object>>();
        BigDecimal total = BigDecimal.ZERO;
        for (var line : quantities.entrySet()) {
            var rows = db.queryForList("SELECT id,name,price,stock FROM products WHERE id=? FOR UPDATE",line.getKey());
            if (rows.isEmpty()) throw conflict("A product is no longer available.");
            var product = rows.getFirst();
            if (((Number)product.get("stock")).intValue() < line.getValue()) throw conflict("Insufficient stock for " + product.get("name") + ".");
            total = total.add(((BigDecimal)product.get("price")).multiply(BigDecimal.valueOf(line.getValue())));
            products.add(product);
        }
        db.update("INSERT INTO shop_orders(customer_id,request_key,request_hash,recipient,address,total,currency) VALUES (?,?,?,?,?,?,'NZD')",customer,input.requestKey(),hash,input.recipient().trim(),input.address().trim(),total);
        long id = db.queryForObject("SELECT LAST_INSERT_ID()",Long.class);
        for (var product : products) {
            long productId = ((Number)product.get("id")).longValue();
            int quantity = quantities.get(productId);
            db.update("INSERT INTO order_lines(order_id,product_id,name,unit_price,quantity) VALUES (?,?,?,?,?)",id,productId,product.get("name"),product.get("price"),quantity);
            db.update("UPDATE products SET stock=stock-? WHERE id=?",quantity,productId);
        }
        return detail(id,customer,false);
    }
    private String fingerprint(Checkout input, SortedMap<Long,Integer> quantities) {
        try {
            // Length-prefix delivery fields to avoid ambiguous separators.
            String text = input.recipient().length()+":"+input.recipient()+input.address().length()+":"+input.address()+quantities;
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8)));
        } catch (java.security.NoSuchAlgorithmException impossible) { throw new IllegalStateException(impossible); }
    }
    public List<Map<String,Object>> list(long customer, boolean admin, int page) {
        return db.queryForList("SELECT id,status,CAST(total AS CHAR) AS total,currency,created_at AS createdAt FROM shop_orders "
            + (admin ? "" : "WHERE customer_id=? ") + "ORDER BY id DESC LIMIT 25 OFFSET ?",
            admin ? new Object[]{page*25} : new Object[]{customer,page*25});
    }
    public Map<String,Object> detail(long id,long customer,boolean admin) {
        var rows = db.queryForList("SELECT id,customer_id AS customerId,status,recipient,address,CAST(total AS CHAR) AS total,currency,created_at AS createdAt FROM shop_orders WHERE id=?" + (admin ? "" : " AND customer_id=?"), admin ? new Object[]{id} : new Object[]{id,customer});
        if (rows.isEmpty()) throw new ResponseStatusException(NOT_FOUND,"Order not found.");
        var order = rows.getFirst();
        order.put("lines",db.queryForList("SELECT product_id AS productId,name,CAST(unit_price AS CHAR) AS unitPrice,quantity FROM order_lines WHERE order_id=? ORDER BY product_id",id));
        return order;
    }
    @Transactional
    public Map<String,Object> transition(long id,long customer,boolean admin,String target) {
        if (!Set.of("CANCELLED","SHIPPED").contains(target)) throw new ResponseStatusException(BAD_REQUEST,"Invalid order status.");
        var rows = db.queryForList("SELECT status,customer_id FROM shop_orders WHERE id=? FOR UPDATE",id);
        if (rows.isEmpty() || (!admin && ((Number)rows.getFirst().get("customer_id")).longValue()!=customer))
            throw new ResponseStatusException(NOT_FOUND,"Order not found.");
        String current = (String)rows.getFirst().get("status");
        if (current.equals(target)) return detail(id,customer,admin);
        if (!current.equals("PLACED") || (!admin && !target.equals("CANCELLED"))) throw conflict("Only placed orders can be cancelled or shipped.");
        if (target.equals("CANCELLED")) {
            var lines = db.queryForList("SELECT product_id,quantity FROM order_lines WHERE order_id=? ORDER BY product_id",id);
            for (var line : lines) {
                db.queryForObject("SELECT id FROM products WHERE id=? FOR UPDATE",Long.class,line.get("product_id"));
                db.update("UPDATE products SET stock=stock+? WHERE id=?",line.get("quantity"),line.get("product_id"));
            }
        }
        db.update("UPDATE shop_orders SET status=? WHERE id=?",target,id);
        return detail(id,customer,admin);
    }
}
