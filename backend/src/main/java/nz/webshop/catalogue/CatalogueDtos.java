package nz.webshop.catalogue;

import java.util.List;

public final class CatalogueDtos {
    private CatalogueDtos() {}

    public record CategoryView(Long id, String name) {
        static CategoryView from(Category category) {
            return new CategoryView(category.getId(), category.getName());
        }
    }

    // Money is a decimal string. Browser floating-point conversion is unnecessary for display.
    public record ProductView(Long id, String name, String description, String price,
                              String currency, int stock, String imagePath, CategoryView category) {
        static ProductView from(Product product) {
            return new ProductView(product.getId(), product.getName(), product.getDescription(),
                    product.getPrice().toPlainString(), product.getCurrency(), product.getStock(),
                    product.getImagePath(), CategoryView.from(product.getCategory()));
        }
    }

    public record ProductPage(List<ProductView> items, int page, int size, long totalItems,
                              int totalPages) {}
}
