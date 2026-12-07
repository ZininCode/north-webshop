package nz.webshop.controller;

import java.util.List;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Positive;
import nz.webshop.dto.CheckoutRequest;
import nz.webshop.dto.OrderResponse;
import nz.webshop.dto.OrderSummaryResponse;
import nz.webshop.service.AccountService;
import nz.webshop.service.OrderService;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** The signed-in customer's own orders. The customer id always comes from the session, never the request. */
@RestController
@RequestMapping("/api/orders")
public class OrderController {
    private final OrderService orders;
    private final AccountService accounts;

    public OrderController(OrderService orders, AccountService accounts) {
        this.orders = orders;
        this.accounts = accounts;
    }

    @PostMapping
    public OrderResponse checkout(@AuthenticationPrincipal OidcUser user, @Valid @RequestBody CheckoutRequest request) {
        return orders.checkout(customerId(user), request);
    }

    @GetMapping
    public List<OrderSummaryResponse> orders(@AuthenticationPrincipal OidcUser user,
                                             @RequestParam(defaultValue = "0") @Min(0) @Max(10000) int page) {
        return orders.customerOrders(customerId(user), page);
    }

    @GetMapping("/{id}")
    public OrderResponse order(@AuthenticationPrincipal OidcUser user, @PathVariable @Positive long id) {
        return orders.customerOrder(customerId(user), id);
    }

    @PostMapping("/{id}/cancel")
    public OrderResponse cancel(@AuthenticationPrincipal OidcUser user, @PathVariable @Positive long id) {
        return orders.cancelByCustomer(customerId(user), id);
    }

    private long customerId(OidcUser user) {
        return accounts.customerId(user.getIssuer().toString(), user.getSubject());
    }
}
