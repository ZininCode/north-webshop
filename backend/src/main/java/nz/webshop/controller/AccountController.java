package nz.webshop.controller;

import jakarta.validation.Valid;
import nz.webshop.dto.CustomerResponse;
import nz.webshop.dto.ProfileRequest;
import nz.webshop.service.AccountService;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/account")
public class AccountController {
    private final AccountService accounts;

    public AccountController(AccountService accounts) {
        this.accounts = accounts;
    }

    @PutMapping
    public CustomerResponse updateProfile(@AuthenticationPrincipal OidcUser user,
                                          @Valid @RequestBody ProfileRequest request) {
        long customerId = accounts.customerId(user.getIssuer().toString(), user.getSubject());
        return accounts.updateProfile(customerId, request);
    }
}
