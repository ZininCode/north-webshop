package nz.webshop.controller;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;
import nz.webshop.dto.PageResponse;
import nz.webshop.dto.ProductResponse;
import nz.webshop.service.ProductService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/products")
public class ProductController {
    private final ProductService products;

    public ProductController(ProductService products) {
        this.products = products;
    }

    @GetMapping
    public PageResponse<ProductResponse> products(@RequestParam(defaultValue = "") @Size(max = 120) String q,
                                                  @RequestParam(required = false) @Positive Long categoryId,
                                                  @RequestParam(defaultValue = "0") @Min(0) @Max(10000) int page,
                                                  @RequestParam(defaultValue = "12") @Min(1) @Max(48) int size) {
        return products.products(q, categoryId, page, size);
    }

    @GetMapping("/{id}")
    public ProductResponse product(@PathVariable @Positive long id) {
        return products.product(id);
    }
}
