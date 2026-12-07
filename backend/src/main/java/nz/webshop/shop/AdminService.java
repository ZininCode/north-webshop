package nz.webshop.shop;

import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import nz.webshop.dto.OrderResponse;
import nz.webshop.dto.OrderSummaryResponse;
import nz.webshop.model.OrderStatus;
import nz.webshop.service.OrderService;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;
import static nz.webshop.shop.ShopDtos.*;

/** Admin authorization belongs at the service boundary as well as in the UI. */
@Service
public class AdminService {
    private final JdbcTemplate db;
    private final OrderService orders;
    public AdminService(JdbcTemplate db, OrderService orders) {
        this.db = db;
        this.orders = orders;
    }
    public List<Map<String,Object>> products(int page) {
        return db.queryForList("SELECT id,name,description,CAST(price AS CHAR) AS price,stock,image_path AS imagePath,category_id AS categoryId FROM products ORDER BY id LIMIT 25 OFFSET ?", page * 25);
    }
    public void createCategory(CategoryInput input) {
        db.update("INSERT INTO categories(name) VALUES (?)", input.name().trim());
    }
    public void updateCategory(long id, CategoryInput input) {
        exists(db.update("UPDATE categories SET name=? WHERE id=?", input.name().trim(), id));
    }
    public void deleteCategory(long id) {
        exists(db.update("DELETE FROM categories WHERE id=?", id));
    }
    public void createProduct(ProductInput input) {
        db.update("INSERT INTO products(name,description,price,currency,stock,image_path,category_id) VALUES (?,?,?,'NZD',?,?,?)",
            input.name().trim(), input.description().trim(), input.price(), input.stock(), input.imagePath(), input.categoryId());
    }
    public void updateProduct(long id, ProductInput input) {
        if (input.expectedStock() == null) throw new ResponseStatusException(BAD_REQUEST, "Original stock is required when editing.");
        // Atomic stock comparison prevents a stale admin form overwriting a checkout deduction.
        int changed = db.update("UPDATE products SET name=?,description=?,price=?,stock=?,image_path=?,category_id=? WHERE id=? AND stock=?",
            input.name().trim(), input.description().trim(), input.price(), input.stock(), input.imagePath(), input.categoryId(), id, input.expectedStock());
        if (changed == 0) throw new ResponseStatusException(CONFLICT, "Product changed or was removed. Reload before editing.");
    }
    public void deleteProduct(long id) {
        exists(db.update("DELETE FROM products WHERE id=?", id));
    }
    public List<OrderSummaryResponse> orders(int page) {
        return orders.allOrders(page);
    }
    public OrderResponse order(long id) {
        return orders.order(id);
    }
    public OrderResponse status(long id, String status) {
        return orders.changeStatusByAdmin(id, OrderStatus.valueOf(status));
    }
    private void exists(int count) {
        if (count == 0) throw new ResponseStatusException(NOT_FOUND, "Resource not found.");
    }
}
