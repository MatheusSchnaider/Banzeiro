#!/bin/sh
# Monta banzeiro-site.zip com os arquivos que vão para a pasta public_html da HostGator.
set -e
cd "$(dirname "$0")"
rm -f banzeiro-site.zip
zip -q banzeiro-site.zip index.html 404.html .htaccess robots.txt sitemap.xml \
  favicon.svg favicon-48.png apple-touch-icon.png og-image.png
echo "Pronto: banzeiro-site.zip"
