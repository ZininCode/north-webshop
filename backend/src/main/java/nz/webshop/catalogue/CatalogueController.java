package nz.webshop.catalogue;

import java.util.List;
import jakarta.validation.constraints.*;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;
import static nz.webshop.catalogue.CatalogueDtos.*;

@RestController
@RequestMapping("/api")
@Validated
public class CatalogueController {
    private final CatalogueService catalogue;

    public CatalogueController(CatalogueService catalogue) { this.catalogue = catalogue; }

    @GetMapping("/categories")
    public List<CategoryView> categories() { return catalogue.categories(); }

    @GetMapping("/products")
    public ProductPage products(@RequestParam(defaultValue = "") @Size(max = 120) String q,
                                @RequestParam(required = false) @Positive Long categoryId,
                                @RequestParam(defaultValue = "0") @Min(0) @Max(10000) int page,
                                @RequestParam(defaultValue = "12") @Min(1) @Max(48) int size) {
        return catalogue.products(q, categoryId, page, size);
    }

    @GetMapping("/products/{id}")
    public ProductView product(@PathVariable @Positive long id) { return catalogue.product(id); }
}
