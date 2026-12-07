package nz.webshop.config;

import nz.webshop.service.AccountService;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.security.authorization.AuthorizationDecision;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.core.Authentication;
import org.springframework.security.oauth2.client.oidc.userinfo.OidcUserService;
import org.springframework.security.oauth2.client.registration.ClientRegistrationRepository;
import org.springframework.security.oauth2.core.OAuth2AuthenticationException;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;

@Configuration
@EnableWebSecurity
public class SecurityConfig {
    @Bean
    SecurityFilterChain security(HttpSecurity http, ObjectProvider<ClientRegistrationRepository> googleLogin,
                                 ObjectProvider<AccountService> accounts,
                                 @Value("${webshop.frontend-url:http://127.0.0.1:3000}") String frontendUrl) throws Exception {
        http.authorizeHttpRequests(auth -> auth
                .requestMatchers(HttpMethod.GET, "/api/health").permitAll()
                .requestMatchers("/error", "/api/auth/me", "/api/auth/csrf", "/oauth2/**", "/login/oauth2/**").permitAll()
                .requestMatchers(HttpMethod.GET, "/api/categories", "/api/products", "/api/products/*").permitAll()
                .requestMatchers("/api/admin/**").access((authentication, request) ->
                        new AuthorizationDecision(isAdmin(authentication.get(), accounts)))
                .requestMatchers("/api/account", "/api/orders", "/api/orders/**").authenticated()
                .anyRequest().denyAll())
            .formLogin(form -> form.disable())
            .httpBasic(basic -> basic.disable())
            .logout(logout -> logout.logoutUrl("/api/auth/logout")
                    .logoutSuccessHandler((request, response, authentication) -> response.setStatus(204)))
            .requestCache(cache -> cache.disable())
            .exceptionHandling(errors -> errors.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.FORBIDDEN)));

        if (googleLogin.getIfAvailable() != null) {
            var googleUsers = new OidcUserService();
            var redirects = new GoogleLoginRedirects(frontendUrl);
            http.oauth2Login(login -> login
                    .userInfoEndpoint(info -> info.oidcUserService(request -> {
                        OidcUser user = googleUsers.loadUser(request);
                        if (!Boolean.TRUE.equals(user.getEmailVerified())) {
                            throw new OAuth2AuthenticationException("verified_email_required");
                        }
                        accounts.getObject().register(user.getIssuer().toString(), user.getSubject(),
                                user.getEmail(), user.getFullName());
                        return user;
                    }))
                    .successHandler(redirects)
                    .failureHandler(redirects));
        }
        return http.build();
    }

    /** Admin rights come only from the customers table, never from session authorities. */
    private static boolean isAdmin(Authentication authentication, ObjectProvider<AccountService> accounts) {
        return authentication.getPrincipal() instanceof OidcUser user
                && accounts.getObject().isAdmin(user.getIssuer().toString(), user.getSubject());
    }
}
