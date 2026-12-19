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

- Com o ID preenchido, aparece um aviso de cookies. O GA4 só é carregado depois que a pessoa toca em **Aceitar**. A escolha fica salva no navegador, e o link "Cookies e estatísticas de visita", no rodapé, deixa mudar de ideia. Quem recusa ou ignora o aviso não entra nas estatísticas, e quem recusa depois de aceitar para de ser contado na hora.
- Como as páginas mudam pelo `#` da URL, cada troca de página envia um `page_view` com o título da página (que já traz o nome da praia), o endereço completo e os parâmetros `rota` (`home`, `spot`, `mapa`…) e `praia`.
- Eventos enviados: `favoritar` (`praia`, `acao`), `search` (`search_term`, `resultados`), `escolher_dia` (`praia`, `dia`, de 0 = hoje a 6) e `trocar_tema` (`tema`). Os cliques para Google Maps e Google Earth entram como cliques de saída da medição otimizada.
- Para analisar os eventos crus em SQL, ligue a exportação gratuita para o BigQuery em **Admin > Links de produtos > BigQuery**.

## Publicar na HostGator (banzeirosurf.com)

O site é estático: só arquivos HTML e imagens, sem banco de dados.

1. Monte o pacote com `sh empacotar.sh` (ou use a publicação automática, abaixo). Ele cria `banzeiro-site.zip` só com os arquivos que vão para o servidor.
2. No cPanel da HostGator, abra o **Gerenciador de Arquivos** e entre em `public_html`.
3. Envie o `.zip` com **Carregar**, clique nele com o botão direito, escolha **Extrair** e apague o `.zip`. Na primeira vez, apague também a página padrão da HostGator, se houver.
4. Em **SSL/TLS Status**, confira se o certificado gratuito (AutoSSL) está ativo para `banzeirosurf.com` e `www.banzeirosurf.com`.

### Publicação automática

A cada mudança na `main`, o GitHub Actions (`.github/workflows/hostgator.yml`) envia os arquivos do site para a HostGator por FTP com TLS e confere se `https://banzeirosurf.com/` respondeu com a versão nova. Ele só substitui os arquivos do site: não apaga nada no servidor. Para ligar:

1. No cPanel, em **Contas FTP**, crie uma conta só para o site, com o diretório `public_html` (o padrão sugerido é `public_html/nome-da-conta`; apague o final para ficar só `public_html`).
2. Anote o nome do servidor do cPanel (na lateral, em **Informações gerais** ou **Server Information**, algo como `br123.hostgator.com.br`). Use esse nome e não `ftp.banzeirosurf.com`, porque o certificado do FTP é do servidor da HostGator.
3. No GitHub, em **Settings > Secrets and variables > Actions > New repository secret**, crie `FTP_SERVER` (o nome do servidor), `FTP_USERNAME` (o usuário completo, como `site@banzeirosurf.com`) e `FTP_PASSWORD`.
4. Em **Actions > Publicar na HostGator > Run workflow**, rode uma vez para testar.

Sem os segredos, a publicação fica desligada e só mostra um aviso. Se usar a conta principal do cPanel em vez de uma conta só para o site, crie também o segredo `FTP_DIR` com o valor `public_html`.

O `.htaccess` manda todo acesso para `https://banzeirosurf.com` (sem `www`), mostra o `404.html` nos endereços que não existem e liga compressão e cache das imagens. No Gerenciador de Arquivos, ele só aparece com **Configurações > Mostrar arquivos ocultos**.

O GitHub Pages (`matheusschnaider.github.io/Banzeiro/`) pode continuar no ar: a URL canônica aponta para o domínio, então os buscadores tratam o domínio como o endereço oficial.

## SEO e arquivos do site

- `index.html`: título, descrição, URL canônica, Open Graph, Twitter Cards, dados estruturados (`WebSite`) e ícones. O título da aba muda em cada página (praia, mapa, regiões, sobre).
- `og-image.png` (1200 × 630): imagem que aparece ao compartilhar o link. `favicon.svg`, `favicon-48.png` e `apple-touch-icon.png`: ícones.
- `404.html`: página de erro com a identidade do site. Usa endereços completos (`https://banzeirosurf.com/...`) porque aparece em qualquer endereço inexistente.
- `sitemap.xml` e `robots.txt`: o site é uma página só com rotas por `#`, que os buscadores não tratam como páginas separadas, então o sitemap lista apenas a página inicial.
- Envie o sitemap (`https://banzeirosurf.com/sitemap.xml`) pelo Google Search Console.
- Se o site mudar de endereço (por exemplo, um domínio próprio), atualize a URL em `index.html` (canônica, `og:url`, `og:image`, `twitter:image` e JSON-LD), em `sitemap.xml`, em `robots.txt` nos endereços do `404.html` e no `.htaccess`.
