package nz.webshop.shop;

import java.util.Map;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.springframework.web.bind.annotation.*;
import static nz.webshop.shop.ShopDtos.*;

@RestController
@RequestMapping("/api/admin")
public class AdminController {
    private final AdminService admin;
    public AdminController(AdminService admin) { this.admin = admin; }
    @GetMapping("/products")
    public Object products(@RequestParam(defaultValue="0") @Min(0) @Max(10000) int page) {
        return admin.products(page);
    }
    @PostMapping("/categories")
    public Object createCategory(@Valid @RequestBody CategoryInput input) {
        admin.createCategory(input); return Map.of("saved", true);
    }
    @PutMapping("/categories/{id}")
    public Object updateCategory(@PathVariable @Positive long id, @Valid @RequestBody CategoryInput input) {
        admin.updateCategory(id, input); return Map.of("saved", true);
    }
    @DeleteMapping("/categories/{id}")
    public void deleteCategory(@PathVariable @Positive long id) { admin.deleteCategory(id); }
    @PostMapping("/products")
    public Object createProduct(@Valid @RequestBody ProductInput input) {
        admin.createProduct(input); return Map.of("saved", true);
    }
    @PutMapping("/products/{id}")
    public Object updateProduct(@PathVariable @Positive long id, @Valid @RequestBody ProductInput input) {
        admin.updateProduct(id, input); return Map.of("saved", true);
    }
    @DeleteMapping("/products/{id}")
    public void deleteProduct(@PathVariable @Positive long id) { admin.deleteProduct(id); }
    @GetMapping("/orders")
    public Object orders(@RequestParam(defaultValue="0") @Min(0) @Max(10000) int page) { return admin.orders(page); }
    @GetMapping("/orders/{id}")
    public Object order(@PathVariable @Positive long id) { return admin.order(id); }
    @PutMapping("/orders/{id}/status")
    public Object status(@PathVariable @Positive long id, @Valid @RequestBody State input) { return admin.status(id, input.status()); }
}
