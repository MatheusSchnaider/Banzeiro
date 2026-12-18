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

## Favoritas

Em cada praia há o botão "Favoritar". A página "Minhas praias favoritas" (`#favoritas`) mostra as praias salvas, com a onda de agora e o melhor dia da semana, e leva à página de cada praia. As favoritas ficam salvas só no navegador da pessoa (localStorage), sem conta nem servidor.

## Estatísticas de visita (Google Analytics 4)

O site já vem preparado para o GA4, mas fica desligado até você colar o ID de medição.

1. Em [analytics.google.com](https://analytics.google.com), crie uma propriedade e um fluxo de dados **Web** com o endereço do site.
2. Copie o ID de medição (`G-XXXXXXXXXX`) e cole em `const GA_ID = '';`, no começo do `<script>` do `index.html`.
3. No fluxo de dados, em **Medição otimizada > Visualizações de página > Mostrar configurações avançadas**, desligue "Mudanças de página com base em eventos do histórico do navegador". O site envia as visualizações sozinho, e deixar isso ligado conta cada página duas vezes.
4. Em **Admin > Definições personalizadas**, crie as dimensões de evento `rota`, `praia`, `acao`, `dia` e `tema`, e a métrica `resultados`, para usá-las nos relatórios.

Como funciona:

- Com o ID preenchido, aparece um aviso de cookies. O GA4 só é carregado depois que a pessoa toca em **Aceitar**. A escolha fica salva no navegador, e o link "Cookies e estatísticas de visita", no rodapé, deixa mudar de ideia. Quem recusa ou ignora o aviso não entra nas estatísticas.
- Como as páginas mudam pelo `#` da URL, cada troca de página envia um `page_view` com o título da página (que já traz o nome da praia), o endereço completo e os parâmetros `rota` (`home`, `spot`, `mapa`…) e `praia`.
- Eventos enviados: `favoritar` (`praia`, `acao`), `search` (`search_term`, `resultados`), `escolher_dia` (`praia`, `dia`, de 0 = hoje a 6) e `trocar_tema` (`tema`). Os cliques para Google Maps e Google Earth entram como cliques de saída da medição otimizada.
- Para analisar os eventos crus em SQL, ligue a exportação gratuita para o BigQuery em **Admin > Links de produtos > BigQuery**.

## Visual

- Fontes: Barlow Condensed nos títulos e números grandes, Barlow no texto e nos controles.
- Cores (variáveis em `:root`): papel frio `#EEF1EE`, tinta azul-marinho `#0F2B3A` e azul do mar `#1D5C7E`. O laranja de boia (`--signal`, `#C2410C`) fica só para destaques: o melhor dia, a hora de agora e a página atual no menu.
- As barras de onda mudam de cor pela altura, em cinco degraus (`--w1` a `--w5`: até 0,5 m, 1 m, 1,5 m, 2,5 m e acima).
- O painel "Agora" da página inicial é sempre escuro, nos dois temas.

## Publicar no GitHub Pages

1. Settings > Pages
2. Source: Deploy from a branch
3. Branch: `main`, pasta `/ (root)`, Save
4. O site fica em `https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`

## SEO e arquivos do site

- `index.html`: título, descrição, URL canônica, Open Graph, Twitter Cards, dados estruturados (`WebSite`) e ícones. O título da aba muda em cada página (praia, mapa, regiões, sobre).
- `og-image.png` (1200 × 630): imagem que aparece ao compartilhar o link. `favicon.svg`, `favicon-48.png` e `apple-touch-icon.png`: ícones.
- `404.html`: página de erro com a identidade do site. Usa caminhos absolutos (`/Banzeiro/...`) porque aparece em qualquer endereço inexistente.
- `sitemap.xml` e `robots.txt`: o site é uma página só com rotas por `#`, que os buscadores não tratam como páginas separadas, então o sitemap lista apenas a página inicial.
- Num site de projeto do GitHub Pages (`usuario.github.io/Banzeiro/`), os buscadores só leem o `robots.txt` na raiz do domínio, então o daqui só vale com domínio próprio. Até lá, envie o sitemap pelo Google Search Console.
- Se o site mudar de endereço (por exemplo, um domínio próprio), atualize a URL em `index.html` (canônica, `og:url`, `og:image`, `twitter:image` e JSON-LD), em `sitemap.xml`, em `robots.txt` e os caminhos `/Banzeiro/` do `404.html`.
