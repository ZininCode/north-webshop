package nz.webshop.shop;

import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;
import static nz.webshop.shop.ShopDtos.*;

/** Admin authorization belongs at the service boundary as well as in the UI. */
@Service
public class AdminService {
    private final Accounts accounts;
    private final JdbcTemplate db;
    private final Orders orders;
    public AdminService(Accounts accounts, JdbcTemplate db, Orders orders) {
        this.accounts = accounts;
        this.db = db;
        this.orders = orders;
    }
    public List<Map<String,Object>> products(Authentication auth, int page) {
        accounts.admin(auth);
        return db.queryForList("SELECT id,name,description,CAST(price AS CHAR) AS price,stock,image_path AS imagePath,category_id AS categoryId FROM products ORDER BY id LIMIT 25 OFFSET ?", page * 25);
    }
    public void createCategory(Authentication auth, CategoryInput input) {
        accounts.admin(auth);
        db.update("INSERT INTO categories(name) VALUES (?)", input.name().trim());
    }
    public void updateCategory(Authentication auth, long id, CategoryInput input) {
        accounts.admin(auth);
        exists(db.update("UPDATE categories SET name=? WHERE id=?", input.name().trim(), id));
    }
    public void deleteCategory(Authentication auth, long id) {
        accounts.admin(auth);
        exists(db.update("DELETE FROM categories WHERE id=?", id));
    }
    public void createProduct(Authentication auth, ProductInput input) {
        accounts.admin(auth);
        db.update("INSERT INTO products(name,description,price,currency,stock,image_path,category_id) VALUES (?,?,?,'NZD',?,?,?)",
            input.name().trim(), input.description().trim(), input.price(), input.stock(), input.imagePath(), input.categoryId());
    }
    public void updateProduct(Authentication auth, long id, ProductInput input) {
        accounts.admin(auth);
        if (input.expectedStock() == null) throw new ResponseStatusException(BAD_REQUEST, "Original stock is required when editing.");
        // Atomic stock comparison prevents a stale admin form overwriting a checkout deduction.
        int changed = db.update("UPDATE products SET name=?,description=?,price=?,stock=?,image_path=?,category_id=? WHERE id=? AND stock=?",
            input.name().trim(), input.description().trim(), input.price(), input.stock(), input.imagePath(), input.categoryId(), id, input.expectedStock());
        if (changed == 0) throw new ResponseStatusException(CONFLICT, "Product changed or was removed. Reload before editing.");
    }
    public void deleteProduct(Authentication auth, long id) {
        accounts.admin(auth);
        exists(db.update("DELETE FROM products WHERE id=?", id));
    }
    public List<Map<String,Object>> orders(Authentication auth, int page) {
        accounts.admin(auth);
        return orders.list(accounts.id(auth), true, page);
    }
    public Map<String,Object> order(Authentication auth, long id) {
        accounts.admin(auth);
        return orders.detail(id, accounts.id(auth), true);
    }
    public Map<String,Object> status(Authentication auth, long id, String status) {
        accounts.admin(auth);
        return orders.transition(id, accounts.id(auth), true, status);
    }
    private void exists(int count) {
        if (count == 0) throw new ResponseStatusException(NOT_FOUND, "Resource not found.");
    }
}
