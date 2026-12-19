#!/bin/sh
# Junta os arquivos que vão para a pasta public_html da HostGator.
#   sh empacotar.sh          cria banzeiro-site.zip (para enviar à mão pelo cPanel)
#   sh empacotar.sh PASTA    copia os arquivos para PASTA (usado pela publicação automática)
set -e
cd "$(dirname "$0")"
FILES="index.html 404.html .htaccess robots.txt sitemap.xml favicon.svg favicon-48.png apple-touch-icon.png og-image.png"
if [ -n "$1" ]; then
  mkdir -p "$1"
  cp $FILES "$1"/
  echo "Pronto: arquivos copiados para $1"
else
  rm -f banzeiro-site.zip
  zip -q banzeiro-site.zip $FILES
  echo "Pronto: banzeiro-site.zip"
fi
