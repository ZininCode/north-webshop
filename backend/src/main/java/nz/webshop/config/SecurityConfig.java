package nz.webshop.config;

import nz.webshop.shop.Accounts;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.oauth2.client.registration.ClientRegistrationRepository;
import org.springframework.security.oauth2.client.oidc.userinfo.OidcUserService;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;

@Configuration
@EnableWebSecurity
public class SecurityConfig {
    @Bean
    SecurityFilterChain security(HttpSecurity http, ObjectProvider<ClientRegistrationRepository> clients,
                                 ObjectProvider<Accounts> accounts,
                                 @Value("${webshop.frontend-url:http://127.0.0.1:3000}") String frontendUrl) throws Exception {
        http.authorizeHttpRequests(auth -> auth
                .requestMatchers(HttpMethod.GET, "/api/health").permitAll()
                .requestMatchers("/error", "/api/auth/me", "/api/auth/csrf", "/oauth2/**", "/login/oauth2/**").permitAll()
                .requestMatchers(HttpMethod.GET, "/api/categories", "/api/products", "/api/products/*").permitAll()
                .requestMatchers("/api/account", "/api/orders", "/api/orders/**", "/api/admin/**").authenticated()
                .anyRequest().denyAll())
            .formLogin(form -> form.disable()).httpBasic(basic -> basic.disable())
            .logout(logout -> logout.logoutUrl("/api/auth/logout").logoutSuccessHandler((req,res,a) -> res.setStatus(204)))
            .requestCache(cache -> cache.disable())
            .exceptionHandling(errors -> errors.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.FORBIDDEN)));
        if (clients.getIfAvailable() != null) {
            var delegate = new OidcUserService();
            var redirects = new GoogleLoginRedirects(frontendUrl);
            http.oauth2Login(login -> login.userInfoEndpoint(info -> info.oidcUserService(request -> {
                var user = delegate.loadUser(request);
                accounts.getObject().register(user);
                return user;
            })).successHandler(redirects).failureHandler(redirects));
        }
        return http.build();
    }
}
