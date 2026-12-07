package nz.webshop.service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.SortedMap;
import java.util.TreeMap;
import jakarta.validation.Valid;
import nz.webshop.dto.CheckoutLineRequest;
import nz.webshop.dto.CheckoutRequest;
import nz.webshop.dto.OrderResponse;
import nz.webshop.dto.OrderSummaryResponse;
import nz.webshop.exception.ConflictException;
import nz.webshop.exception.InvalidRequestException;
import nz.webshop.exception.NotFoundException;
import nz.webshop.model.Order;
import nz.webshop.model.OrderLine;
import nz.webshop.model.OrderStatus;
import nz.webshop.model.Product;
import nz.webshop.repository.CustomerRepository;
import nz.webshop.repository.OrderRepository;
import nz.webshop.repository.ProductRepository;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.validation.annotation.Validated;

@Service
@Validated
public class OrderService {
    private static final int PAGE_SIZE = 25;

    private final OrderRepository orders;
    private final ProductRepository products;
    private final CustomerRepository customers;

    public OrderService(OrderRepository orders, ProductRepository products, CustomerRepository customers) {
        this.orders = orders;
        this.products = products;
        this.customers = customers;
    }

    /**
     * Places an order atomically: either every line is stored and every stock level reduced, or nothing.
     * Repeating a submission with the same request key returns the original order.
     */
    @Transactional
    public OrderResponse checkout(long customerId, @Valid CheckoutRequest request) {
        // Serialise this customer's submissions before looking up the request key.
        customers.findByIdForUpdate(customerId).orElseThrow(() -> new NotFoundException("Customer not found."));

        SortedMap<Long, Integer> quantities = quantitiesByProduct(request.lines());
        String hash = fingerprint(request, quantities);
        var previous = orders.findByCustomerIdAndRequestKey(customerId, request.requestKey());
        if (previous.isPresent()) {
            if (!previous.get().getRequestHash().equals(hash)) {
                throw new ConflictException("This checkout key was already used for a different order.");
            }
            return OrderResponse.from(previous.get());
        }

        // Lock products in ascending id order so simultaneous checkouts cannot deadlock or oversell.
        var lockedProducts = new ArrayList<Product>();
        for (var line : quantities.entrySet()) {
            Product product = products.findByIdForUpdate(line.getKey())
                    .orElseThrow(() -> new ConflictException("A product is no longer available."));
            if (product.getStock() < line.getValue()) {
                throw new ConflictException("Insufficient stock for " + product.getName() + ".");
            }
            lockedProducts.add(product);
        }

        var order = new Order(customerId, request.requestKey(), hash, request.recipient().trim(),
                request.address().trim());
        for (Product product : lockedProducts) {
            int quantity = quantities.get(product.getId());
            order.addLine(product, quantity);
            product.removeStock(quantity);
        }
        return OrderResponse.from(orders.saveAndFlush(order));
    }

    @Transactional(readOnly = true)
    public List<OrderSummaryResponse> customerOrders(long customerId, int page) {
        return orders.findByCustomerIdOrderByIdDesc(customerId, PageRequest.of(page, PAGE_SIZE)).stream()
                .map(OrderSummaryResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public List<OrderSummaryResponse> allOrders(int page) {
        return orders.findAllByOrderByIdDesc(PageRequest.of(page, PAGE_SIZE)).stream()
                .map(OrderSummaryResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public OrderResponse customerOrder(long customerId, long orderId) {
        return orders.findByIdAndCustomerId(orderId, customerId)
                .map(OrderResponse::from)
                .orElseThrow(OrderService::notFound);
    }

    @Transactional(readOnly = true)
    public OrderResponse order(long orderId) {
        return orders.findById(orderId).map(OrderResponse::from).orElseThrow(OrderService::notFound);
    }

    @Transactional
    public OrderResponse cancelByCustomer(long customerId, long orderId) {
        Order order = orders.findByIdForUpdate(orderId)
                .filter(found -> found.getCustomerId() == customerId)
                .orElseThrow(OrderService::notFound);
        return changeStatus(order, OrderStatus.CANCELLED);
    }

    @Transactional
    public OrderResponse changeStatusByAdmin(long orderId, OrderStatus target) {
        if (target == OrderStatus.PLACED) {
            throw new InvalidRequestException("Invalid order status.");
        }
        return changeStatus(orders.findByIdForUpdate(orderId).orElseThrow(OrderService::notFound), target);
    }

    /** Only placed orders change status. Cancelling returns the ordered quantities to stock. */
    private OrderResponse changeStatus(Order order, OrderStatus target) {
        if (order.getStatus() == target) {
            return OrderResponse.from(order);
        }
        if (order.getStatus() != OrderStatus.PLACED) {
            throw new ConflictException("Only placed orders can be cancelled or shipped.");
        }
        if (target == OrderStatus.CANCELLED) {
            for (OrderLine line : order.getLines()) {
                products.findByIdForUpdate(line.getProductId()).orElseThrow().addStock(line.getQuantity());
            }
        }
        order.setStatus(target);
        return OrderResponse.from(order);
    }

    private static SortedMap<Long, Integer> quantitiesByProduct(List<CheckoutLineRequest> lines) {
        var quantities = new TreeMap<Long, Integer>();
        for (var line : lines) {
            if (quantities.putIfAbsent(line.productId(), line.quantity()) != null) {
                throw new InvalidRequestException("Duplicate product lines are not allowed.");
            }
        }
        return quantities;
    }

    /** Length prefixes keep different recipient/address splits from producing the same text. */
    private static String fingerprint(CheckoutRequest request, SortedMap<Long, Integer> quantities) {
        String text = request.recipient().length() + ":" + request.recipient()
                + request.address().length() + ":" + request.address() + quantities;
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }

    private static NotFoundException notFound() {
        return new NotFoundException("Order not found.");
    }
}
