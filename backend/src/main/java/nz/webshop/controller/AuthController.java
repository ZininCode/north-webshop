package nz.webshop.controller;

import nz.webshop.dto.AuthStatusResponse;
import nz.webshop.dto.CsrfResponse;
import nz.webshop.service.AccountService;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.client.registration.ClientRegistrationRepository;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Sign-in state for the frontend. Google sign-in and logout themselves are handled by Spring Security. */
@RestController
@RequestMapping("/api/auth")
public class AuthController {
    private final AccountService accounts;
    private final ObjectProvider<ClientRegistrationRepository> googleLogin;

    public AuthController(AccountService accounts, ObjectProvider<ClientRegistrationRepository> googleLogin) {
        this.accounts = accounts;
        this.googleLogin = googleLogin;
    }

    @GetMapping("/me")
    public AuthStatusResponse me(@AuthenticationPrincipal OidcUser user) {
        boolean loginAvailable = googleLogin.getIfAvailable() != null;
        if (user == null) {
            return new AuthStatusResponse(false, loginAvailable, null);
        }
        return new AuthStatusResponse(true, loginAvailable,
                accounts.customer(user.getIssuer().toString(), user.getSubject()));
    }

    @GetMapping("/csrf")
    public CsrfResponse csrf(CsrfToken token) {
        return new CsrfResponse(token.getHeaderName(), token.getToken());
    }
}
