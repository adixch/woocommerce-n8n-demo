<?php
/**
 * Pokaz lokalny: pozwala WooCommerce wysyłać webhooki do witryny uruchomionej na tym samym komputerze.
 * WordPress nie wysyła zapytań pod adresy prywatne ani na porty inne niż 80, 443 i 8080.
 * W sklepie, którego witryna ma publiczny adres, ten plik jest zbędny.
 */
add_filter('http_request_host_is_external', fn($zewnetrzny, $host) => $zewnetrzny || $host === 'host.docker.internal', 10, 2);
add_filter('http_allowed_safe_ports', fn($porty) => [...$porty, 3000]);
// Witryna pokazu bywa wyłączona, a WooCommerce po pięciu nieudanych wysyłkach sam wyłącza webhook.
add_filter('woocommerce_max_webhook_delivery_failures', fn() => PHP_INT_MAX);
