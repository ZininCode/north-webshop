package nz.webshop.catalogue;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import nz.webshop.config.SecurityConfig;
import nz.webshop.error.ApiErrors;
import static nz.webshop.catalogue.CatalogueDtos.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;

@WebMvcTest(controllers = CatalogueController.class, excludeAutoConfiguration = UserDetailsServiceAutoConfiguration.class)
@Import({SecurityConfig.class, ApiErrors.class})
class CatalogueControllerTest {
    @Autowired MockMvc mvc;
    @MockitoBean CatalogueService catalogue;

    @Test
    void anonymousCustomersCanReadTheCatalogue() throws Exception {
        when(catalogue.products("", null, 0, 12)).thenReturn(new ProductPage(List.of(), 0, 12, 0, 0));
        mvc.perform(get("/api/products")).andExpect(status().isOk()).andExpect(jsonPath("$.items").isEmpty());
    }

    @Test
    void invalidParametersAreBadRequests() throws Exception {
        for (String params : List.of("page=-1", "page=10001", "size=0", "size=49", "categoryId=0", "page=abc", "q=" + "a".repeat(121))) {
            mvc.perform(get("/api/products?" + params)).andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.detail").value("Invalid catalogue parameters."));
        }
        verifyNoInteractions(catalogue);
    }

    @Test
    void noWriteOrAdminEndpointsArePublic() throws Exception {
        mvc.perform(post("/api/products")).andExpect(status().isForbidden());
        mvc.perform(post("/api/products").with(csrf())).andExpect(status().isForbidden());
        mvc.perform(get("/api/admin/products")).andExpect(status().isForbidden());
        verifyNoInteractions(catalogue);
    }
}
