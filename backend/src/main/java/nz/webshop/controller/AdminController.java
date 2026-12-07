package nz.webshop.controller;

import java.util.List;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Positive;
import nz.webshop.dto.AdminProductResponse;
import nz.webshop.dto.CategoryRequest;
import nz.webshop.dto.OrderResponse;
import nz.webshop.dto.OrderStatusRequest;
import nz.webshop.dto.OrderSummaryResponse;
import nz.webshop.dto.ProductRequest;
import nz.webshop.dto.SavedResponse;
import nz.webshop.model.OrderStatus;
import nz.webshop.service.AdminService;
import nz.webshop.service.OrderService;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Administrator endpoints. Admin rights come only from the customers table, never from session authorities. */
@RestController
@RequestMapping("/api/admin")
@PreAuthorize("@accountService.isAdmin(principal.issuer.toString(), principal.subject)")
public class AdminController {
    private final AdminService admin;
    private final OrderService orders;

    public AdminController(AdminService admin, OrderService orders) {
        this.admin = admin;
        this.orders = orders;
    }

    @GetMapping("/products")
    public List<AdminProductResponse> products(@RequestParam(defaultValue = "0") @Min(0) @Max(10000) int page) {
        return admin.products(page);
    }

    @PostMapping("/products")
    public SavedResponse createProduct(@Valid @RequestBody ProductRequest request) {
        admin.createProduct(request);
        return SavedResponse.SAVED;
    }

    @PutMapping("/products/{id}")
    public SavedResponse updateProduct(@PathVariable @Positive long id, @Valid @RequestBody ProductRequest request) {
        admin.updateProduct(id, request);
        return SavedResponse.SAVED;
    }

    @DeleteMapping("/products/{id}")
    public void deleteProduct(@PathVariable @Positive long id) {
        admin.deleteProduct(id);
    }

    @PostMapping("/categories")
    public SavedResponse createCategory(@Valid @RequestBody CategoryRequest request) {
        admin.createCategory(request);
        return SavedResponse.SAVED;
    }

    @PutMapping("/categories/{id}")
    public SavedResponse updateCategory(@PathVariable @Positive long id, @Valid @RequestBody CategoryRequest request) {
        admin.updateCategory(id, request);
        return SavedResponse.SAVED;
    }

    @DeleteMapping("/categories/{id}")
    public void deleteCategory(@PathVariable @Positive long id) {
        admin.deleteCategory(id);
    }

    @GetMapping("/orders")
    public List<OrderSummaryResponse> orders(@RequestParam(defaultValue = "0") @Min(0) @Max(10000) int page) {
        return orders.allOrders(page);
    }

    @GetMapping("/orders/{id}")
    public OrderResponse order(@PathVariable @Positive long id) {
        return orders.order(id);
    }

    @PutMapping("/orders/{id}/status")
    public OrderResponse changeOrderStatus(@PathVariable @Positive long id,
                                           @Valid @RequestBody OrderStatusRequest request) {
        return orders.changeStatusByAdmin(id, OrderStatus.valueOf(request.status()));
    }
}
