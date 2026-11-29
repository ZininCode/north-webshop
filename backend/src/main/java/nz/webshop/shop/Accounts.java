package nz.webshop.shop;

import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import static org.springframework.http.HttpStatus.*;

@Service
public class Accounts {
    private final JdbcTemplate db;
    public Accounts(JdbcTemplate db) { this.db = db; }
    @Transactional
    public void register(OidcUser user) {
        if (!Boolean.TRUE.equals(user.getEmailVerified())) throw new org.springframework.security.oauth2.core.OAuth2AuthenticationException("verified_email_required");
        db.update("INSERT INTO customers(issuer,subject,email,display_name) VALUES (?,?,?,?) ON DUPLICATE KEY UPDATE email=VALUES(email)",
            user.getIssuer().toString(), user.getSubject(), user.getEmail(), safeName(user.getFullName()));
    }
    private String safeName(String name) { return name == null ? "Customer" : name.substring(0, Math.min(120,name.length())); }
    public Map<String,Object> current(Authentication auth) {
        if (auth == null || !(auth.getPrincipal() instanceof OidcUser user)) throw new ResponseStatusException(UNAUTHORIZED, "Sign in with Google.");
        var rows = db.queryForList("SELECT id,email,display_name AS displayName,role,recipient,address FROM customers WHERE issuer=? AND subject=?", user.getIssuer().toString(), user.getSubject());
        if (rows.isEmpty()) throw new ResponseStatusException(UNAUTHORIZED, "Account unavailable.");
        return rows.getFirst();
    }
    public Map<String,Object> updateProfile(Authentication auth, ShopDtos.Profile input) {
        long id = id(auth);
        db.update("UPDATE customers SET display_name=?,recipient=?,address=? WHERE id=?",
            input.displayName().trim(), input.recipient().trim(), input.address().trim(), id);
        return current(auth);
    }
    public long id(Authentication auth) { return ((Number)current(auth).get("id")).longValue(); }
    public void admin(Authentication auth) {
        if (!"ADMIN".equals(current(auth).get("role"))) throw new ResponseStatusException(FORBIDDEN, "Administrator access required.");
    }
}
