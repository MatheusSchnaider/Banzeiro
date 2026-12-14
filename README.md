# Banzeiro

Surf & Ocean Data. Previsão, ondas e condições do mar para quem vive o surf. O mar não para.

Site estático de uma página (`index.html`). Esta versão usa **dados de exemplo**; a previsão real ainda será conectada.

## Mapa

A página **Mapa** (`#mapa`) mostra as praias em imagem de satélite, com um ponto por praia que abre a previsão. Cada praia também tem um mapa de satélite e links para o Google Maps e o Google Earth. O mapa usa [Leaflet](https://leafletjs.com) com imagens da Esri (satélite) e do OpenStreetMap (mapa), sem chave de API.

## Publicar no GitHub Pages

1. Settings > Pages
2. Source: Deploy from a branch
3. Branch: `main`, pasta `/ (root)`, Save
4. O site fica em `https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`
