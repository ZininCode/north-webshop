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
import nz.webshop.repository.ProductRepository;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Product and category management. Access is restricted to administrators by AdminController.
 * Deleting a product or category that is still referenced fails with a database constraint (HTTP 409).
 */
@Service
public class AdminService {
    private static final int PAGE_SIZE = 25;

    private final ProductRepository products;
    private final CategoryRepository categories;

    public AdminService(ProductRepository products, CategoryRepository categories) {
        this.products = products;
        this.categories = categories;
    }

    @Transactional(readOnly = true)
    public List<AdminProductResponse> products(int page) {
        return products.findAll(PageRequest.of(page, PAGE_SIZE, Sort.by("id"))).stream()
                .map(AdminProductResponse::from).toList();
    }

    @Transactional
    public void createCategory(CategoryRequest request) {
        categories.saveAndFlush(new Category(request.name().trim()));
    }

    @Transactional
    public void updateCategory(long id, CategoryRequest request) {
        categories.findById(id).orElseThrow(AdminService::notFound).rename(request.name().trim());
        categories.flush();
    }

    @Transactional
    public void deleteCategory(long id) {
        categories.delete(categories.findById(id).orElseThrow(AdminService::notFound));
        categories.flush();
    }

    @Transactional
    public void createProduct(ProductRequest request) {
        products.saveAndFlush(new Product(request.name().trim(), request.description().trim(), request.price(),
                request.stock(), request.imagePath(), categories.getReferenceById(request.categoryId())));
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
                request.imagePath(), categories.getReferenceById(request.categoryId()));
        products.flush();
    }

    @Transactional
    public void deleteProduct(long id) {
        products.delete(products.findById(id).orElseThrow(AdminService::notFound));
        products.flush();
    }

    private static NotFoundException notFound() {
        return new NotFoundException("Resource not found.");
    }
}
