package nz.webshop.config;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.authentication.TestingAuthenticationToken;
import org.springframework.security.oauth2.core.OAuth2AuthenticationException;
import org.springframework.security.oauth2.core.OAuth2Error;
import static org.assertj.core.api.Assertions.assertThat;

@ExtendWith(OutputCaptureExtension.class)
class GoogleLoginRedirectsTest {
    private final GoogleLoginRedirects redirects = new GoogleLoginRedirects("http://127.0.0.1:3000");
    private MockHttpServletRequest backendRequest() {
        var request = new MockHttpServletRequest();
        request.setServerName("127.0.0.1");
        request.setServerPort(8090);
        return request;
    }
    @Test void successfulLoginReturnsToFrontendDespiteBackendHost() throws Exception {
        var response = new MockHttpServletResponse();
        redirects.onAuthenticationSuccess(backendRequest(), response, new TestingAuthenticationToken("synthetic", null));
        assertThat(response.getRedirectedUrl()).isEqualTo("http://127.0.0.1:3000/#!/account");
    }
    @Test void failureReturnsToFrontendWithSafeCodeWithoutProviderDetails(CapturedOutput output) throws Exception {
        var response = new MockHttpServletResponse();
        var error = new OAuth2Error("invalid_token_response", "SYNTHETIC_PRIVATE_PROVIDER_DETAIL", null);
        redirects.onAuthenticationFailure(backendRequest(), response, new OAuth2AuthenticationException(error));
        assertThat(response.getRedirectedUrl()).isEqualTo("http://127.0.0.1:3000/#!/account?login=failed&reason=invalid_token_response");
        assertThat(output.getAll()).contains("invalid_token_response").doesNotContain("SYNTHETIC_PRIVATE_PROVIDER_DETAIL");
    }
    @Test void unrecognizedProviderCodesAreNotExposedOrLogged(CapturedOutput output) throws Exception {
        var response = new MockHttpServletResponse();
        redirects.onAuthenticationFailure(backendRequest(), response,
            new OAuth2AuthenticationException(new OAuth2Error("SYNTHETIC_SECRET_IN_ERROR_CODE")));
        assertThat(response.getRedirectedUrl()).endsWith("reason=authentication_failed");
        assertThat(output.getAll()).doesNotContain("SYNTHETIC_SECRET_IN_ERROR_CODE");
    }
    @Test void frontendDestinationCanBeConfiguredWithoutDoubleSlashes() throws Exception {
        var response = new MockHttpServletResponse();
        new GoogleLoginRedirects("http://127.0.0.1:3300/").onAuthenticationSuccess(backendRequest(), response,
            new TestingAuthenticationToken("synthetic", null));
        assertThat(response.getRedirectedUrl()).isEqualTo("http://127.0.0.1:3300/#!/account");
    }

    @Test void wrappedGoogleRejectionExposesOnlyTheStandardErrorCode(CapturedOutput output) throws Exception {
        var response = new MockHttpServletResponse();
        var error = new OAuth2Error("invalid_token_response",
            "401: {\"error\":\"invalid_client\",\"error_description\":\"SYNTHETIC_PRIVATE_DESCRIPTION\"}", null);
        redirects.onAuthenticationFailure(backendRequest(), response, new OAuth2AuthenticationException(error));
        assertThat(response.getRedirectedUrl()).endsWith("reason=invalid_client");
        assertThat(output.getAll()).doesNotContain("SYNTHETIC_PRIVATE_DESCRIPTION");
    }

    @Test void nestedTokenExchangeErrorRetainsTheSpecificProviderCode() throws Exception {
        var response = new MockHttpServletResponse();
        var cause = new org.springframework.security.oauth2.core.OAuth2AuthorizationException(new OAuth2Error("invalid_grant"));
        redirects.onAuthenticationFailure(backendRequest(), response,
            new OAuth2AuthenticationException(new OAuth2Error("invalid_token_response"), cause));
        assertThat(response.getRedirectedUrl()).endsWith("reason=invalid_grant");
    }

    @Test void networkFailureIsDistinguishedFromRejectedCredentials(CapturedOutput output) throws Exception {
        var response = new MockHttpServletResponse();
        redirects.onAuthenticationFailure(backendRequest(), response,
            new OAuth2AuthenticationException(new OAuth2Error("invalid_token_response"),
                new javax.net.ssl.SSLHandshakeException("SYNTHETIC_PRIVATE_TLS_DETAIL")));
        assertThat(response.getRedirectedUrl()).endsWith("reason=token_tls_error");
        assertThat(output.getAll()).doesNotContain("SYNTHETIC_PRIVATE_TLS_DETAIL");
    }

    @Test void unknownWrappedProviderCodeRemainsPrivate(CapturedOutput output) throws Exception {
        var response = new MockHttpServletResponse();
        var error = new OAuth2Error("invalid_token_response", "{\"error\":\"synthetic_private_code\"}", null);
        redirects.onAuthenticationFailure(backendRequest(), response, new OAuth2AuthenticationException(error));
        assertThat(response.getRedirectedUrl()).endsWith("reason=invalid_token_response");
        assertThat(output.getAll()).doesNotContain("synthetic_private_code");
    }
}
