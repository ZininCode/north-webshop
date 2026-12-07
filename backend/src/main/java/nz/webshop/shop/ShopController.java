package nz.webshop.shop;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import nz.webshop.service.AccountService;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.web.bind.annotation.*;
import static nz.webshop.shop.ShopDtos.*;

@RestController
public class ShopController {
    private final AccountService accounts;
    private final Orders orders;
    public ShopController(AccountService accounts, Orders orders) { this.accounts = accounts; this.orders = orders; }
    private long id(OidcUser user) { return accounts.customerId(user.getIssuer().toString(), user.getSubject()); }
    @PostMapping("/api/orders") public Object checkout(@AuthenticationPrincipal OidcUser user,@Valid @RequestBody Checkout input) { return orders.checkout(id(user),input); }
    @GetMapping("/api/orders") public Object list(@AuthenticationPrincipal OidcUser user,@RequestParam(defaultValue="0") @Min(0) @Max(10000) int page) { return orders.list(id(user),false,page); }
    @GetMapping("/api/orders/{id}") public Object detail(@AuthenticationPrincipal OidcUser user,@PathVariable @Positive long id) { return orders.detail(id,id(user),false); }
    @PostMapping("/api/orders/{id}/cancel") public Object cancel(@AuthenticationPrincipal OidcUser user,@PathVariable @Positive long id) { return orders.transition(id,id(user),false,"CANCELLED"); }
}
