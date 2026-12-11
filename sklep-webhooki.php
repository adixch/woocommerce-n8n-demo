<?php
/**
 * Pokaz lokalny: pozwala WooCommerce wysyłać webhooki do witryny uruchomionej na tym samym komputerze.
 * WordPress nie wysyła zapytań pod adresy prywatne ani na porty inne niż 80, 443 i 8080.
 * W sklepie, którego witryna ma publiczny adres, ten plik jest zbędny.
 */
// Wyjątek obejmuje tylko adres witryny; inne adresy prywatne i porty WordPress nadal odrzuca.
$do_witryny = fn($url) => str_starts_with($url, 'http://host.docker.internal:3000/');
add_filter('http_request_host_is_external', fn($zewnetrzny, $host, $url) => $zewnetrzny || $do_witryny($url), 10, 3);
add_filter('http_allowed_safe_ports', fn($porty, $host, $url) => $do_witryny($url) ? [...$porty, 3000] : $porty, 10, 3);
// Kolejka w tle nie rusza tu sama (WordPress w Dockerze nie połączy się ze sobą pod localhost:8088),
// więc zawiadomienia dla witryny wychodzą od razu, w tym samym zapytaniu co zapis produktu.
add_filter('woocommerce_webhook_deliver_async', fn($w_tle, $webhook) => $w_tle && !$do_witryny($webhook->get_delivery_url()), 10, 2);
// Witryna pokazu bywa wyłączona, a WooCommerce po pięciu nieudanych wysyłkach sam wyłącza webhook.
add_filter('woocommerce_max_webhook_delivery_failures', fn() => PHP_INT_MAX);
