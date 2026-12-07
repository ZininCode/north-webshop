package nz.webshop.controller;

import java.util.List;
import nz.webshop.config.SecurityConfig;
import nz.webshop.dto.PageResponse;
import nz.webshop.exception.ApiExceptionHandler;
import nz.webshop.service.ProductService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers = ProductController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import({SecurityConfig.class, ApiExceptionHandler.class})
class ProductControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean ProductService products;

    @Test
    void anonymousCustomersCanReadProducts() throws Exception {
        when(products.products("", null, 0, 12)).thenReturn(new PageResponse<>(List.of(), 0, 12, 0, 0));
        mvc.perform(get("/api/products")).andExpect(status().isOk()).andExpect(jsonPath("$.items").isEmpty());
    }

    @Test
    void invalidParametersAreBadRequests() throws Exception {
        for (String params : List.of("page=-1", "page=10001", "size=0", "size=49", "categoryId=0", "page=abc",
                "q=" + "a".repeat(121))) {
            mvc.perform(get("/api/products?" + params)).andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.detail").value("Invalid request parameters."));
        }
        verifyNoInteractions(products);
    }

    @Test
    void noWriteOrAdminEndpointsArePublic() throws Exception {
        mvc.perform(post("/api/products")).andExpect(status().isForbidden()); // missing CSRF token
        mvc.perform(post("/api/products").with(csrf())).andExpect(status().isUnauthorized()); // not signed in
        mvc.perform(get("/api/admin/products")).andExpect(status().isUnauthorized());
        verifyNoInteractions(products);
    }
}
