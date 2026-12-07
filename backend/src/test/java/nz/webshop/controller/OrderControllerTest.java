package nz.webshop.controller;

import nz.webshop.config.SecurityConfig;
import nz.webshop.exception.ApiExceptionHandler;
import nz.webshop.service.AccountService;
import nz.webshop.service.OrderService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers = OrderController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import({SecurityConfig.class, ApiExceptionHandler.class})
class OrderControllerTest {
    private static final String CART = """
            {"requestKey":"11111111-1111-1111-1111-111111111111","recipient":"Example","address":"Test Road",
             "lines":[{"productId":1,"quantity":2}]}""";

    @Autowired MockMvc mvc;
    @MockitoBean AccountService accounts;
    @MockitoBean OrderService orders;

    @Test
    void ordersRequireSignIn() throws Exception {
        mvc.perform(get("/api/orders")).andExpect(status().isUnauthorized());
        verifyNoInteractions(orders);
    }

    @Test
    void checkoutUsesTheSignedInIdentityInsteadOfASubmittedCustomerId() throws Exception {
        when(accounts.customerId("https://accounts.google.com", "alice")).thenReturn(7L);
        mvc.perform(post("/api/orders").with(TestLogins.alice()).with(csrf()).contentType("application/json")
                        .content(CART.replace("{\"requestKey\"", "{\"customerId\":999,\"requestKey\"")))
                .andExpect(status().isOk());
        verify(orders).checkout(eq(7L), any());
    }

    @Test
    void invalidQuantitiesAndMissingCsrfNeverReachCheckout() throws Exception {
        String zeroQuantity = CART.replace("\"quantity\":2", "\"quantity\":0");
        mvc.perform(post("/api/orders").with(TestLogins.alice()).contentType("application/json").content(zeroQuantity))
                .andExpect(status().isForbidden());
        mvc.perform(post("/api/orders").with(TestLogins.alice()).with(csrf()).contentType("application/json")
                .content(zeroQuantity)).andExpect(status().isBadRequest());
        mvc.perform(post("/api/orders").with(TestLogins.alice()).with(csrf()).contentType("application/json")
                .content(CART.replace("{\"productId\":1,\"quantity\":2}", "null"))).andExpect(status().isBadRequest());
        verifyNoInteractions(orders);
    }
}
