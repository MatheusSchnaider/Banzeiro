# Banzeiro

Surf & Ocean Data. Previsão, ondas e condições do mar para quem vive o surf. O mar não para.

Site estático de uma página (`index.html`), com previsão real para 22 praias de Santa Catarina.

## Dados

- Fonte: [Open-Meteo](https://open-meteo.com/) (licença CC BY 4.0, uso não comercial gratuito). O navegador de cada visitante busca a previsão direto da Open-Meteo, sem servidor.
- Ondas e ondulação: modelo MFWAM (Météo-France), grade de cerca de 9 km. Cada praia usa a célula de mar do modelo mais próxima (`sea` em `SPOTS`); praias vizinhas podem compartilhar a mesma célula.
- Vento, rajadas e temperatura da água: seleção automática de modelos da Open-Meteo.
- A previsão fica guardada no navegador por 1 hora. Se a Open-Meteo falhar, o site mostra os últimos dados (até 24 h) com aviso de desatualizado.
- Para adicionar uma praia, inclua-a em `SPOTS` e na sua região em `REGIONS`. `face` é a direção para onde a praia está voltada, em graus, usada para classificar o vento em terral, lateral ou maral.
- Se o site passar a ter fins comerciais, é preciso contratar um plano da Open-Meteo.

## Mapa

A página **Mapa** (`#mapa`) mostra as praias em imagem de satélite, com um ponto por praia que abre a previsão. Cada praia também tem um mapa de satélite e links para o Google Maps e o Google Earth. O mapa usa [Leaflet](https://leafletjs.com) com imagens da Esri (satélite) e do OpenStreetMap (mapa), sem chave de API.

## Publicar no GitHub Pages

1. Settings > Pages
2. Source: Deploy from a branch
3. Branch: `main`, pasta `/ (root)`, Save
4. O site fica em `https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`
