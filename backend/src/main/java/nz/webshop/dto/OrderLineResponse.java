package nz.webshop.dto;

import nz.webshop.model.OrderLine;

public record OrderLineResponse(Long productId, String name, String unitPrice, int quantity) {
    public static OrderLineResponse from(OrderLine line) {
        return new OrderLineResponse(line.getProductId(), line.getName(), line.getUnitPrice().toPlainString(),
                line.getQuantity());
    }
}
