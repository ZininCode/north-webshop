package nz.webshop.dto;

import java.time.Instant;
import java.util.List;
import nz.webshop.model.Order;
import nz.webshop.model.OrderStatus;

public record OrderResponse(Long id, Long customerId, OrderStatus status, String recipient, String address,
                            String total, String currency, Instant createdAt, List<OrderLineResponse> lines) {
    public static OrderResponse from(Order order) {
        return new OrderResponse(order.getId(), order.getCustomerId(), order.getStatus(), order.getRecipient(),
                order.getAddress(), order.getTotal().toPlainString(), order.getCurrency(), order.getCreatedAt(),
                order.getLines().stream().map(OrderLineResponse::from).toList());
    }
}
