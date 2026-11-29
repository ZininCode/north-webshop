package nz.webshop.catalogue;

import java.util.List;
import java.util.Locale;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import static nz.webshop.catalogue.CatalogueDtos.*;

@Service
@Transactional(readOnly = true)
public class CatalogueService {
    private final ProductRepository products;
    private final CategoryRepository categories;

    public CatalogueService(ProductRepository products, CategoryRepository categories) {
        this.products = products;
        this.categories = categories;
    }

    public List<CategoryView> categories() {
        return categories.findAll(Sort.by("name")).stream().map(CategoryView::from).toList();
    }

    public ProductView product(long id) {
        return ProductView.from(products.findById(id).orElseThrow(
                () -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Product not found")));
    }

    public ProductPage products(String query, Long categoryId, int page, int size) {
        if (categoryId != null && !categories.existsById(categoryId)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Category not found");
        }
        Specification<Product> filter = (root, criteria, cb) -> cb.conjunction();
        if (categoryId != null) {
            filter = filter.and((root, criteria, cb) -> cb.equal(root.get("category").get("id"), categoryId));
        }
        String search = query.strip().toLowerCase(Locale.ROOT);
        if (!search.isEmpty()) {
            String pattern = "%" + escapeLike(search) + "%";
            filter = filter.and((root, criteria, cb) -> cb.or(
                    cb.like(cb.lower(root.get("name")), pattern, '!'),
                    cb.like(cb.lower(root.get("description")), pattern, '!')));
        }
        var result = products.findAll(filter, PageRequest.of(page, size, Sort.by("name").and(Sort.by("id"))));
        return new ProductPage(result.map(ProductView::from).getContent(), page, size,
                result.getTotalElements(), result.getTotalPages());
    }

    static String escapeLike(String value) {
        return value.replace("!", "!!").replace("%", "!%").replace("_", "!_");
    }
}
