package nz.webshop.config;

import java.util.Set;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.security.core.AuthenticationException;
import org.springframework.security.oauth2.core.OAuth2AuthenticationException;
import org.springframework.security.oauth2.core.OAuth2AuthorizationException;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.web.client.RestClientResponseException;
import java.util.regex.Pattern;
import org.springframework.security.web.authentication.AuthenticationFailureHandler;
import org.springframework.security.web.authentication.SimpleUrlAuthenticationSuccessHandler;

/** Explicit frontend destinations work even when a development proxy changes the Host header. */
public class GoogleLoginRedirects extends SimpleUrlAuthenticationSuccessHandler implements AuthenticationFailureHandler {
    private static final Logger log = LoggerFactory.getLogger(GoogleLoginRedirects.class);
    private static final Set<String> SAFE_CODES = Set.of("access_denied", "authorization_request_not_found",
        "invalid_state_parameter", "invalid_token_response", "invalid_user_info_response", "invalid_id_token",
        "invalid_client", "invalid_grant", "unauthorized_client", "deleted_client", "invalid_request",
        "server_error", "temporarily_unavailable", "verified_email_required");
    private static final Pattern PROVIDER_CODE = Pattern.compile("\"error\"\\s*:\\s*\"([a-z_]+)\"");
    private final String accountUrl;

    public GoogleLoginRedirects(String frontendUrl) {
        accountUrl = frontendUrl.replaceAll("/+$", "") + "/#!/account";
        setDefaultTargetUrl(accountUrl);
        setAlwaysUseDefaultTargetUrl(true);
    }

    @Override
    public void onAuthenticationFailure(HttpServletRequest request, HttpServletResponse response,
                                        AuthenticationException exception) throws IOException {
        String code = diagnosticCode(exception);
        // Never log exception messages, tokens, provider responses or credentials.
        log.warn("Google sign-in failed: {}", code);
        response.sendRedirect(accountUrl + "?login=failed&reason=" + code);
    }

    private static String diagnosticCode(AuthenticationException exception) {
        String fallback = "authentication_failed";
        Throwable cause = exception;
        for (int depth = 0; cause != null && depth < 12; depth++, cause = cause.getCause()) {
            if (cause instanceof java.net.UnknownHostException) return "token_dns_error";
            if (cause instanceof javax.net.ssl.SSLException) return "token_tls_error";
            if (cause instanceof java.net.SocketTimeoutException || cause instanceof java.net.http.HttpTimeoutException)
                return "token_timeout";
            if (cause instanceof java.net.ConnectException) return "token_connection_error";
            OAuth2Error error = cause instanceof OAuth2AuthenticationException auth ? auth.getError()
                : cause instanceof OAuth2AuthorizationException authorization ? authorization.getError() : null;
            if (error != null) {
                String code = error.getErrorCode();
                if (SAFE_CODES.contains(code)) {
                    if (!"invalid_token_response".equals(code)) return code;
                    fallback = code;
                }
                String providerCode = providerCode(error.getDescription());
                if (providerCode != null) return providerCode;
            }
            if (cause instanceof RestClientResponseException response) {
                String providerCode = providerCode(response.getResponseBodyAsString());
                if (providerCode != null) return providerCode;
            }
        }
        return fallback;
    }

    private static String providerCode(String response) {
        if (response == null) return null;
        var match = PROVIDER_CODE.matcher(response);
        return match.find() && SAFE_CODES.contains(match.group(1)) ? match.group(1) : null;
    }
}
