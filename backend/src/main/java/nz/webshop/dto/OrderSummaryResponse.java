package nz.webshop.dto;

import java.time.Instant;
import nz.webshop.model.Order;
import nz.webshop.model.OrderStatus;

public record OrderSummaryResponse(Long id, OrderStatus status, String total, String currency, Instant createdAt) {
    public static OrderSummaryResponse from(Order order) {
        return new OrderSummaryResponse(order.getId(), order.getStatus(), order.getTotal().toPlainString(),
                order.getCurrency(), order.getCreatedAt());
    }
}
