package nz.webshop.service;

import java.util.List;
import nz.webshop.dto.AdminProductResponse;
import nz.webshop.dto.CategoryRequest;
import nz.webshop.dto.ProductRequest;
import nz.webshop.exception.ConflictException;
import nz.webshop.exception.InvalidRequestException;
import nz.webshop.exception.NotFoundException;
import nz.webshop.model.Category;
import nz.webshop.model.Product;
import nz.webshop.repository.CategoryRepository;
import nz.webshop.repository.OrderRepository;
import nz.webshop.repository.ProductRepository;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Product and category management. Access is restricted to administrators by AdminController. */
@Service
public class AdminService {
    private static final int PAGE_SIZE = 25;

    private final ProductRepository products;
    private final CategoryRepository categories;
    private final OrderRepository orders;

    public AdminService(ProductRepository products, CategoryRepository categories, OrderRepository orders) {
        this.products = products;
        this.categories = categories;
        this.orders = orders;
    }

    @Transactional(readOnly = true)
    public List<AdminProductResponse> products(int page) {
        return products.findAll(PageRequest.of(page, PAGE_SIZE, Sort.by("id"))).stream()
                .map(AdminProductResponse::from).toList();
    }

    @Transactional
    public void createCategory(CategoryRequest request) {
        String name = request.name().trim();
        if (categories.existsByName(name)) {
            throw new ConflictException("A category with this name already exists.");
        }
        categories.saveAndFlush(new Category(name));
    }

    @Transactional
    public void updateCategory(long id, CategoryRequest request) {
        Category category = categories.findById(id).orElseThrow(AdminService::notFound);
        String name = request.name().trim();
        if (categories.existsByNameAndIdNot(name, id)) {
            throw new ConflictException("A category with this name already exists.");
        }
        category.rename(name);
        categories.flush();
    }

    @Transactional
    public void deleteCategory(long id) {
        Category category = categories.findById(id).orElseThrow(AdminService::notFound);
        if (products.existsByCategoryId(id)) {
            throw new ConflictException("This category still has products. Move or delete them first.");
        }
        categories.delete(category);
        categories.flush();
    }

    @Transactional
    public void createProduct(ProductRequest request) {
        products.saveAndFlush(new Product(request.name().trim(), request.description().trim(), request.price(),
                request.stock(), request.imagePath(), category(request.categoryId())));
    }

    /** The stock check runs on a locked row, so a stale edit form cannot overwrite a checkout's deduction. */
    @Transactional
    public void updateProduct(long id, ProductRequest request) {
        if (request.expectedStock() == null) {
            throw new InvalidRequestException("Original stock is required when editing.");
        }
        Product product = products.findByIdForUpdate(id)
                .filter(found -> found.getStock() == request.expectedStock())
                .orElseThrow(() -> new ConflictException("Product changed or was removed. Reload before editing."));
        product.update(request.name().trim(), request.description().trim(), request.price(), request.stock(),
                request.imagePath(), category(request.categoryId()));
        products.flush();
    }

    /** Ordered products stay, so order history keeps pointing at a real product. */
    @Transactional
    public void deleteProduct(long id) {
        Product product = products.findById(id).orElseThrow(AdminService::notFound);
        if (orders.existsByLinesProductId(id)) {
            throw new ConflictException(
                    "This product has been ordered and cannot be deleted. Set its stock to 0 instead.");
        }
        products.delete(product);
        products.flush();
    }

    private Category category(long id) {
        return categories.findById(id).orElseThrow(() -> new NotFoundException("Category not found."));
    }

    private static NotFoundException notFound() {
        return new NotFoundException("Resource not found.");
    }
}
