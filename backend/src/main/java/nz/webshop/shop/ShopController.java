package nz.webshop.shop;

import java.util.Map;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.security.core.Authentication;
import org.springframework.security.oauth2.client.registration.ClientRegistrationRepository;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.*;
import static nz.webshop.shop.ShopDtos.*;

@RestController
public class ShopController {
    private final Accounts accounts;
    private final Orders orders;
    private final ObjectProvider<ClientRegistrationRepository> clients;
    public ShopController(Accounts accounts,Orders orders,ObjectProvider<ClientRegistrationRepository> clients) {
        this.accounts=accounts;this.orders=orders;this.clients=clients;
    }
    @GetMapping("/api/auth/csrf") public Map<String,String> csrf(CsrfToken token) { return Map.of("headerName",token.getHeaderName(),"token",token.getToken()); }
    @GetMapping("/api/auth/me") public Object me(Authentication auth) {
        if (auth==null) return Map.of("authenticated",false,"loginAvailable",clients.getIfAvailable()!=null);
        return Map.of("authenticated",true,"loginAvailable",clients.getIfAvailable()!=null,"customer",accounts.current(auth));
    }
    @PutMapping("/api/account") public Object profile(Authentication auth,@Valid @RequestBody Profile input) {
        return accounts.updateProfile(auth,input);
    }
    @PostMapping("/api/orders") public Object checkout(Authentication auth,@Valid @RequestBody Checkout input) { return orders.checkout(accounts.id(auth),input); }
    @GetMapping("/api/orders") public Object list(Authentication auth,@RequestParam(defaultValue="0") @Min(0) @Max(10000) int page) { return orders.list(accounts.id(auth),false,page); }
    @GetMapping("/api/orders/{id}") public Object detail(Authentication auth,@PathVariable @Positive long id) { return orders.detail(id,accounts.id(auth),false); }
    @PostMapping("/api/orders/{id}/cancel") public Object cancel(Authentication auth,@PathVariable @Positive long id) { return orders.transition(id,accounts.id(auth),false,"CANCELLED"); }
}
