package nz.webshop.service;

import nz.webshop.dto.PageResponse;
import nz.webshop.dto.ProductResponse;
import nz.webshop.exception.NotFoundException;
import nz.webshop.model.Product;
import nz.webshop.repository.CategoryRepository;
import nz.webshop.repository.ProductRepository;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class ProductService {
    private final ProductRepository products;
    private final CategoryRepository categories;

    public ProductService(ProductRepository products, CategoryRepository categories) {
        this.products = products;
        this.categories = categories;
    }

    public ProductResponse product(long id) {
        return products.findWithCategoryById(id)
                .map(ProductResponse::from)
                .orElseThrow(() -> new NotFoundException("Product not found"));
    }

    public PageResponse<ProductResponse> products(String query, Long categoryId, int page, int size) {
        if (categoryId != null && !categories.existsById(categoryId)) {
            throw new NotFoundException("Category not found");
        }
        Specification<Product> filter = (root, criteria, cb) -> cb.conjunction();
        if (categoryId != null) {
            filter = filter.and((root, criteria, cb) -> cb.equal(root.get("category").get("id"), categoryId));
        }
        // The column collation (utf8mb4_0900_ai_ci) already ignores case and accents.
        String search = query.strip();
        if (!search.isEmpty()) {
            String pattern = "%" + escapeLike(search) + "%";
            filter = filter.and((root, criteria, cb) -> cb.or(
                    cb.like(root.get("name"), pattern, '!'),
                    cb.like(root.get("description"), pattern, '!')));
        }
        var sort = Sort.by("name").and(Sort.by("id"));
        return PageResponse.from(products.findAll(filter, PageRequest.of(page, size, sort)).map(ProductResponse::from));
    }

    /** Search text is matched literally, so % and _ typed by a customer are not wildcards. */
    static String escapeLike(String value) {
        return value.replace("!", "!!").replace("%", "!%").replace("_", "!_");
    }
}
