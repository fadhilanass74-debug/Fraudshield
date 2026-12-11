package com.fraudshield.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.info.Contact;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.servlet.config.annotation.*;

@Configuration
public class AppConfig implements WebMvcConfigurer {

    @Bean
    public RestTemplate restTemplate() {
        return new RestTemplate();
    }

    // CORS — permet au dashboard HTML d'appeler l'API
    @Override
    public void addCorsMappings(CorsRegistry registry) {
        registry.addMapping("/api/**")
                .allowedOrigins("*")
                .allowedMethods("GET", "POST", "PUT", "DELETE", "OPTIONS")
                .allowedHeaders("*");
    }

    @Bean
    public OpenAPI fraudShieldOpenAPI() {
        return new OpenAPI()
            .info(new Info()
                .title("FraudShield API")
                .version("1.0.0")
                .description("Système de détection de fraude multi-établissements financiers.\n\n" +
                    "**Types d'établissements supportés :** banque, assurance, microfinance, dab, mobile_money\n\n" +
                    "**Niveaux de risque :** FAIBLE, MOYEN, ÉLEVÉ, CRITIQUE\n\n" +
                    "Le backend Spring Boot délègue la prédiction au model server Python (port 5001).")
                .contact(new Contact()
                    .name("FraudShield PFE")
                    .email("contact@fraudshield.local")));
    }
}
