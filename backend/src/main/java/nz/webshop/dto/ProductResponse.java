package nz.webshop.dto;

import nz.webshop.model.Product;

/** Money is sent as a decimal string so the browser never rounds it as a floating-point number. */
public record ProductResponse(Long id, String name, String description, String price, String currency,
                              int stock, String imagePath, CategoryResponse category) {
    public static ProductResponse from(Product product) {
        return new ProductResponse(product.getId(), product.getName(), product.getDescription(),
                product.getPrice().toPlainString(), product.getCurrency(), product.getStock(),
                product.getImagePath(), CategoryResponse.from(product.getCategory()));
    }
}
