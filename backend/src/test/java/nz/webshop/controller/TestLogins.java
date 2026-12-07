package nz.webshop.controller;

import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.OidcLoginRequestPostProcessor;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.oidcLogin;

/** Synthetic Google sign-ins for controller tests. */
final class TestLogins {
    private TestLogins() {}

    static OidcLoginRequestPostProcessor alice() {
        return oidcLogin().idToken(token -> token.claim("iss", "https://accounts.google.com").subject("alice"));
    }
}
