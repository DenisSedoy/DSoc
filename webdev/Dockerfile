FROM php:8.3-apache
RUN docker-php-ext-install mysqli
COPY login.php chat.php /var/www/html/
COPY api/ /var/www/html/api/
COPY dal/ /var/www/html/dal/
