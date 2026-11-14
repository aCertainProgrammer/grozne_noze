FROM prestashop/prestashop:8.2-apache

# Self-signed certificate generation
RUN mkdir -p /etc/ssl/private /etc/ssl/certs
RUN openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/ssl/private/ssl-cert-snakeoil.key \
    -out /etc/ssl/certs/ssl-cert-snakeoil.pem \
    -subj "/CN=localhost"

# Apache server reconfig
RUN a2enmod ssl
RUN a2ensite default-ssl