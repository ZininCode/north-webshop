package nz.webshop.dto;

import nz.webshop.model.Product;

public record AdminProductResponse(Long id, String name, String description, String price, int stock,
                                   String imagePath, Long categoryId) {
    public static AdminProductResponse from(Product product) {
        return new AdminProductResponse(product.getId(), product.getName(), product.getDescription(),
                product.getPrice().toPlainString(), product.getStock(), product.getImagePath(),
                product.getCategory().getId());
    }
}
