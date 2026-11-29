package nz.webshop.shop;

import java.util.Map;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import static nz.webshop.shop.ShopDtos.*;

@RestController
@RequestMapping("/api/admin")
public class AdminController {
    private final AdminService admin;
    public AdminController(AdminService admin) { this.admin = admin; }
    @GetMapping("/products")
    public Object products(Authentication auth, @RequestParam(defaultValue="0") @Min(0) @Max(10000) int page) {
        return admin.products(auth, page);
    }
    @PostMapping("/categories")
    public Object createCategory(Authentication auth, @Valid @RequestBody CategoryInput input) {
        admin.createCategory(auth, input); return Map.of("saved", true);
    }
    @PutMapping("/categories/{id}")
    public Object updateCategory(Authentication auth, @PathVariable @Positive long id, @Valid @RequestBody CategoryInput input) {
        admin.updateCategory(auth, id, input); return Map.of("saved", true);
    }
    @DeleteMapping("/categories/{id}")
    public void deleteCategory(Authentication auth, @PathVariable @Positive long id) { admin.deleteCategory(auth, id); }
    @PostMapping("/products")
    public Object createProduct(Authentication auth, @Valid @RequestBody ProductInput input) {
        admin.createProduct(auth, input); return Map.of("saved", true);
    }
    @PutMapping("/products/{id}")
    public Object updateProduct(Authentication auth, @PathVariable @Positive long id, @Valid @RequestBody ProductInput input) {
        admin.updateProduct(auth, id, input); return Map.of("saved", true);
    }
    @DeleteMapping("/products/{id}")
    public void deleteProduct(Authentication auth, @PathVariable @Positive long id) { admin.deleteProduct(auth, id); }
    @GetMapping("/orders")
    public Object orders(Authentication auth, @RequestParam(defaultValue="0") @Min(0) @Max(10000) int page) { return admin.orders(auth, page); }
    @GetMapping("/orders/{id}")
    public Object order(Authentication auth, @PathVariable @Positive long id) { return admin.order(auth, id); }
    @PutMapping("/orders/{id}/status")
    public Object status(Authentication auth, @PathVariable @Positive long id, @Valid @RequestBody State input) { return admin.status(auth, id, input.status()); }
}
