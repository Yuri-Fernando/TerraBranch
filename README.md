# 🌎 TerraBench EarthLab — pipeline científico clima × incêndio, do dado bruto ao benchmark auto-avaliável para agentes de IA

### Python · xarray · Dask · GeoPandas · Rasterio · NetCDF · GeoParquet · COG · Docker

[![ci](https://github.com/Yuri-Fernando/TerraBranch/actions/workflows/ci.yml/badge.svg)](https://github.com/Yuri-Fernando/TerraBranch/actions/workflows/ci.yml)
![benchmark](https://img.shields.io/badge/tarefas%20de%20benchmark-5-2a78d6)
![versão](https://img.shields.io/badge/vers%C3%A3o-v0.1.0-4a5563) ![license](https://img.shields.io/badge/license-MIT-4a5563)

## Status

🟡 **Em desenvolvimento — primeiro milestone completo e testado localmente
(fixture offline determinística), aquisição de dados reais ainda pendente.**

## Descrição / Contexto

**Pesquisa / P&D — projeto em desenvolvimento contínuo.**

TerraBench EarthLab é um ambiente terminal-first de Research Software
Engineering para Ciências da Terra: une dados climáticos, geoespaciais e de
sensoriamento remoto, executa análises científicas reprodutíveis e gera
benchmarks autoavaliáveis para agentes de IA.

Não é um dashboard nem um notebook isolado — é uma pequena infraestrutura
científica: dados → aquisição → QC → harmonização espacial/temporal →
análise → produtos geoespaciais → testes científicos → benchmark → grader
automático. O dashboard Streamlit e o notebook existem, mas são camadas de
apresentação sobre o mesmo pacote e os mesmos artefatos que o CLI produz —
nunca uma segunda implementação da ciência.

> O fixture offline empacotado é **dado sintético determinístico, com a
> mesma forma dos produtos de origem** (ERA5-Land e FIRMS). É seguro para
> testes e demonstrações, mas não é uma observação real e não deve ser
> usado para decisões ambientais. Os conectores de produção (ERA5-Land,
> FIRMS, MapBiomas, IBGE, Sentinel-2, INPE) são deliberadamente a próxima
> fase de ingestão de dados, não algo simulado por engano.

> Nota sobre o nome: o repositório se chama `TerraBranch`; o projeto e o
> pacote Python se chamam **TerraBench EarthLab** (`terrabench`).

---

## 🌱 Como nasceu

A pergunta de partida era simples de enunciar e difícil de responder bem:
*como extremos de calor, déficit de chuva, umidade do solo, cobertura
vegetal e supressão da vegetação se relacionam, no espaço e no tempo, com
focos de incêndio no Brasil?* Essa pergunta aparece cedo em qualquer
pipeline real de ciência climática e de sensoriamento remoto, e é cheia de
armadilhas silenciosas: Kelvin lido como Celsius, eixo de latitude/longitude
invertido, timestamp duplicado, raster categórico reamostrado com
interpolação contínua, baseline de anomalia errado. Nenhuma dessas
armadilhas quebra o código — elas só produzem um número plausível e errado.

A decisão de projeto, documentada no `TerraBench_EarthLab_Master_Spec.txt`
que guiou a construção, foi deliberadamente **não** começar tentando prever
incêndio com machine learning. Primeiro vem a ciência computacional: contrato
de dado explícito, controle de qualidade que detecta os bugs clássicos de
unidade/CRS/tempo, proveniência auditável em cada execução, e um motor de
benchmark que avalia agentes de IA com tolerância numérica — não igualdade
exata — porque ciência real quase nunca bate byte a byte.

O recorte de escopo também foi deliberado: em vez de tentar baixar o Brasil
inteiro de uma vez (caminho certo para um "repo infinito" que nunca fica
pronto), o primeiro milestone trava numa área de interesse pequena e
configurável — São Paulo, agosto de 2024 — e entrega um pipeline
clima × incêndio completo, de ponta a ponta, com cinco tarefas de benchmark
auto-avaliáveis. Sentinel-2, MapBiomas, IBGE e INPE/PRODES-DETER ficam
registrados como próximas fases, não como promessas vagas.

---

## 🎯 Objetivo

- Automatizar a detecção de períodos anormalmente quentes e secos e medir
  anomalias de temperatura, chuva e umidade do solo de forma auditável;
- Cruzar detecções de incêndio (estilo FIRMS) com o clima da célula de grid
  mais próxima, sem confundir unidade, CRS ou eixo de coordenada;
- Produzir artefatos científicos padrão da área (NetCDF CF-1.12,
  GeoParquet, Cloud Optimized GeoTIFF, GeoJSON) com metadados corretos;
- Registrar proveniência completa de cada execução — checksum de entrada,
  consulta espacial/temporal, parâmetros, transformações, versão de
  software, seed, commit Git;
- Gerar tarefas de benchmark autocontidas e objetivamente avaliáveis, com
  grader de tolerância numérica, para testar agentes de IA e terminal.

---

## 🔬 Linha de Pesquisa / Desenvolvimento

- Harmonização científica de unidade, CRS, grid e tempo entre fontes
  heterogêneas (climate reanalysis, detecção ativa de fogo);
- Controle de qualidade determinístico que detecta bugs clássicos de dado
  geoespacial (Kelvin vs Celsius, eixo lat/lon trocado, timestamp ausente
  ou duplicado, raster categórico reamostrado incorretamente);
- Climatologia, anomalia absoluta/relativa e join espacial clima-incêndio
  por vizinho mais próximo;
- Índice experimental de susceptibilidade a incêndio (explicitamente não
  validado, não operacional);
- Proveniência científica reprodutível (CF Conventions, checksums,
  parâmetros, versões, seed);
- Benchmark terminal para agentes de IA com grader de tolerância numérica,
  nos moldes de `numpy.testing.assert_allclose`.

---

## 🏗️ Arquitetura

```text
amostras no formato das fontes (ERA5-Land/FIRMS)
                    |
            contratos de dado / QC
                    |
      unit & time harmonization (K->degC, m->mm, UTC)
                    |
   +----------------+----------------+
   |                                 |
anomalias climáticas            tabela de focos FIRMS
   |                                 |
   +------ join por grid mais próximo ------+
                    |
   NetCDF (CF-1.12) + GeoParquet + COG + GeoJSON
                    |
     proveniência (checksum, params, versão, git commit)
                    |
      benchmark científico (5 tarefas + grader JSON)
```

Toda transformação é determinística e falha explicitamente diante de
unidade desconhecida — nunca converte "no escuro". Dado categórico só aceita
reamostragem por vizinho mais próximo, nunca interpolação contínua.

---

## ⚙️ Funcionamento

1. O comando `terrabench demo` (ou `docker compose run --rm terrabench`)
   gera o fixture sintético ERA5-Land/FIRMS-shaped para São Paulo;
2. O QC valida formato, CRS, ordem de eixo, unidades, timestamps ausentes
   ou duplicados e metadados CF antes de qualquer análise seguir adiante;
3. O motor climático calcula climatologia e anomalia (absoluta/relativa)
   preservando unidade e metadado em cada etapa;
4. O motor de incêndio associa cada foco ao ponto de grid climático mais
   próximo e herda a anomalia correspondente;
5. O motor de eventos consolida tudo em `events.geojson`, com métricas
   agregadas por evento ambiental;
6. Cada execução grava `provenance.json` e `qc_report.json` — a trilha de
   auditoria da análise inteira;
7. O motor de benchmark expõe cinco tarefas (`terrabench task solve/
   evaluate`), cada uma com fixture, solução de referência e grader
   próprio, e consolida tudo em `grader_report.json`.

---

## 🧠 Inteligência / Modelagem

- **Contratos de dado declarativos** (`configs/contracts/`) — nome,
  unidade, CRS, dimensões, frequência temporal e política de nodata
  validados por máquina, não por convenção verbal;
- **Camada de adaptação xclim** (`terrabench.adapters.xclim`) isolando o
  projeto da transição de API da biblioteca para a v1 — decisão de
  arquitetura registrada no próprio código, não só na cabeça de quem
  escreveu;
- **Join espacial por vizinho mais próximo** com coordenadas de latitude e
  longitude independentes, evitando o bug clássico de reamostragem
  contínua sobre dado categórico;
- **Grader estatístico**: `numpy.testing.assert_allclose` com `rtol`/`atol`
  específicos por tarefa, mais verificação recursiva de metadado, unidade,
  CRS, dimensão, tipo e timeout de execução — nunca igualdade exata;
- **Índice de susceptibilidade a incêndio** como combinação ponderada de
  anomalias de temperatura, precipitação e umidade do solo, normalizada em
  `[0, 1]` e documentada como demonstrador de engenharia, não como previsão
  operacional.

---

## 🧪 Desenvolvimento Experimental

```mermaid
flowchart TB
    subgraph R1[" "]
        direction LR
        A["Spec consolidada<br/>fontes, arquitetura, fases, critérios de pronto"] --> B["Foundation<br/>pacote, CLI, Docker, CI, fixtures"] --> C["Earth Data Core<br/>contratos, QC, CRS/tempo, proveniência"] --> D["Scientific Analysis<br/>climatologia, anomalia, clima × incêndio"]
    end
    subgraph R2[" "]
        direction LR
        E["Benchmark Platform<br/>5 tarefas auto-avaliáveis"] --> F["Apresentação<br/>dashboard Streamlit, notebook"] -.-> G["Próxima fase: ingestão real<br/>ERA5-Land, FIRMS, MapBiomas, IBGE, Sentinel-2"]
    end
    R1 --> R2
    style R1 fill:none,stroke:none
    style R2 fill:none,stroke:none
```

O desenho do índice experimental de susceptibilidade a incêndio foi
propositalmente conservador: em vez de apresentá-lo como um modelo
preditivo, o spec que guiou o projeto exigiu normalização explícita,
documentação das limitações e o rótulo "experimental" em qualquer saída
que o contenha — uma decisão de honestidade científica antes de qualquer
decisão de performance.

---

## 🛠️ Tecnologias

**Linguagem:** Python 3.12+

**Ciência/dados:** NumPy · SciPy · pandas · xarray · Dask (opcional)

**Geoespacial:** GeoPandas · Shapely · PyProj · Rasterio

**Climate/Earth Observation:** xclim (via camada de adaptação própria) ·
cf-xarray · odc-stac · pystac-client · rioxarray (extras opcionais)

**Analytics out-of-core:** DuckDB Spatial · PyArrow/GeoParquet (extras)

**Engenharia:** Pydantic · Typer · Rich · Docker · GitHub Actions (CI)

**Apresentação:** Streamlit (dashboard) · Jupyter Lab (notebook tutorial)

**Testes:** pytest · Hypothesis · mypy · Ruff

---

## 📊 Resultados

- **Um único comando Docker** (`docker compose run --rm terrabench`) roda o
  pipeline clima × incêndio de São Paulo e a suíte de cinco tarefas de
  benchmark de ponta a ponta, sem notebook;
- **Cinco tarefas de benchmark** autocontidas (`benchmarks/task_001` a
  `task_005`), cada uma cobrindo um modo de falha científica real: unidade
  Kelvin/Celsius, eixo lat/lon invertido, timestamp ausente/duplicado,
  baseline de anomalia incorreto e associação clima-incêndio errada;
- **Quatro famílias de teste** (`tests/unit`, `tests/integration`,
  `tests/scientific`, `tests/benchmark`) cobrindo desde funções isoladas
  até propriedades numéricas e o motor de benchmark completo;
- **Proveniência e QC em toda execução**: `provenance.json` e
  `qc_report.json` são gerados mesmo na demonstração offline, não só em
  um caminho "de produção" hipotético;
- Pipeline validado via CI (`.github/workflows/ci.yml`) com Ruff, mypy e
  pytest a cada push.

---

## 🚀 Aplicações

- Validação de pipelines de dado climático/geoespacial contra bugs
  clássicos de unidade, CRS e tempo antes de confiar em um resultado;
- Benchmark reproduzível para avaliar agentes de IA e assistentes de
  terminal em tarefas científicas reais, com grader numérico e não apenas
  "a resposta parece certa";
- Base para análises de clima × incêndio em qualquer área de interesse
  configurável, uma vez que os conectores de dado real estejam ligados;
- Material de referência para quem quer entender, na prática, como
  CF Conventions, COG, GeoParquet e proveniência científica se encaixam
  num pipeline reprodutível.

---

## 🔭 Visão de Longo Prazo

```mermaid
flowchart LR
    A["Fixture sintético + AOI São Paulo + 5 tarefas"] --> B["Ingestão real autenticada<br/>ERA5-Land, FIRMS"] --> C["MapBiomas / IBGE<br/>estatística zonal"] --> D["Sentinel-2 via STAC<br/>NDVI · NDMI · NBR · NDWI · EVI"] --> E["PRODES / DETER<br/>incerteza e sensibilidade"] --> F["Zarr · Kerchunk · DuckDB Spatial<br/>catálogo de 20+ tarefas"]
```

---

## 🗺️ Roadmap

**Fase 0 — Foundation** ✅ Concluída
Pacote, CLI, Docker, configuração, CI e fixtures offline sintéticas.

**Fase 1 — Earth Data Core** ✅ Concluída
Ingestão shaped-ERA5/FIRMS, contratos de dado, QC, harmonização de
unidade/CRS/tempo, proveniência.

**Fase 2 — Scientific Analysis** ✅ Concluída
Climatologia, anomalias, join clima-incêndio, motor de eventos, índice
experimental de susceptibilidade, cinco tarefas de benchmark.

**Fase 3 — Camadas de apresentação** ✅ Concluída
Dashboard Streamlit e notebook científico tutorial, ambos consumindo o
mesmo pacote e os mesmos artefatos do CLI.

**Fase 4 — Earth Observation** 🔜 Planejada
STAC, odc-stac, Sentinel-2, máscara SCL, índices espectrais
(NDVI/NDMI/NBR/NDWI/EVI), alinhamento de raster.

**Fase 5 — INPE / Risco** 🔜 Planejada
PRODES/DETER, relações espaciais, relatório de incerteza e sensibilidade
para o índice experimental.

**Fase 6 — Benchmark Platform estendido** 🔜 Planejada
Catálogo de 20+ tarefas, execução em sandbox, limites de tempo/memória,
scoring por suíte.

**Fase 7 — Advanced Research Engineering** 🔜 Planejada
Kerchunk, Pangeo Forge, Zarr, armazenamento em nuvem, DuckDB Spatial
otimizado para dado em larga escala.

---

## 🔮 Próximos Passos

- Conectar a ingestão real e autenticada de ERA5-Land e FIRMS, com
  manifesto de dado cru em cache e proveniência consciente de licença;
- Adicionar estatística zonal IBGE/MapBiomas e validação de grid
  categórico;
- Integrar Sentinel-2 via STAC com máscara SCL e os índices espectrais
  padrão da área;
- Expandir o catálogo de benchmark para além das cinco tarefas iniciais.

---

## 🕓 Histórico e Mudanças

| Versão | Data | O que mudou |
|---|---|---|
| v0.1.0 (milestone 1) | 2026-10-03 | Commit inicial: Fases 0–3 (Foundation, Earth Data Core, Scientific Analysis, camadas de apresentação) e cinco tarefas de benchmark |
| — | 2026-12-10 | Imagens Docker instalam `libexpat1` (correção do job `docker` do CI) |

O repositório ainda não tem tags nem CHANGELOG; a especificação que guiou a construção está em
[`TerraBench_EarthLab_Master_Spec.txt`](TerraBench_EarthLab_Master_Spec.txt).

---

## ⚠️ Limitações

- Todo dado empacotado é sintético (fixture ERA5-Land/FIRMS-shaped); a
  ingestão real e autenticada ainda não está conectada;
- O índice de susceptibilidade a incêndio é experimental, não validado e
  não operacional;
- A área de interesse do primeiro milestone é uma só (São Paulo, agosto de
  2024);
- As imagens Docker partem de `python:3.12-slim` (Debian trixie), que não traz
  `libexpat1`; o GDAL embutido nas wheels do rasterio depende dela, por isso os
  Dockerfiles a instalam via `apt`. Essa ausência derrubou o job `docker` do CI
  no commit inicial (2026-10-03, `ImportError: libexpat.so.1`), corrigida em
  2026-12-10.

---

## Status

🟡 **Em desenvolvimento — primeiro milestone encerrado e reprodutível via
Docker. Ingestão de dado real, Earth Observation via STAC e o restante do
catálogo de benchmark permanecem como próximas fases, não como lacunas
escondidas.**

---

## Contexto / Observações

- Todo dado bundled no repositório é sintético, determinístico e
  explicitamente identificado como tal — não é observação real e não deve
  alimentar decisão ambiental de nenhum tipo;
- O índice de susceptibilidade a incêndio é um demonstrador de engenharia
  experimental, não um produto validado, uma previsão ou uma classificação
  de risco operacional;
- Provedores de dado (ERA5-Land/Copernicus, FIRMS/NASA, MapBiomas, IBGE,
  Sentinel-2/Copernicus, INPE) mantêm suas próprias licenças e exigências
  de atribuição, que este projeto não substitui.

---

## ⚡ Quickstart

```bash
# via Docker — roda o workflow SP + a suíte de 5 tarefas de ponta a ponta
docker compose run --rm terrabench
```

```bash
# desenvolvimento local — Python 3.12+
python -m pip install -e ".[dev]"
terrabench demo --output outputs/demo
pytest
```

```bash
terrabench analyze fire-climate --state SP --start 2024-08-01 --end 2024-08-31
terrabench qc data/samples/era5_land_sp_sample.nc
terrabench task evaluate 004 --submission outputs/task_004
terrabench benchmark run --suite smoke
```

Artefatos gerados em `outputs/docker-demo/`: `analysis.nc` (CF-1.12),
`fires.parquet` (GeoParquet), `fire_susceptibility.tif` (COG experimental),
`events.geojson`, `qc_report.json`, `provenance.json`, `summary.json` e
`grader_report.json`.

Camadas de apresentação opcionais (dashboard e notebook) em
[DASHBOARD.md](DASHBOARD.md).

| Ambiente | Como rodar |
|---|---|
| Docker | `docker compose run --rm terrabench` (dashboard: `docker-compose.dashboard.yml`) |
| Local (Python 3.12+) | `python -m pip install -e ".[dev]"` e os comandos `terrabench` acima |
| Windows (PowerShell) | `run_dashboard.ps1` · `run_notebook.ps1` |
| CI | `.github/workflows/ci.yml` (Ruff, mypy, pytest) |

---

## 📁 Estrutura do repositório

```text
TerraBranch/
├── src/terrabench/
│   ├── adapters/                              # camada de adaptação (ex.: xclim)
│   ├── benchmark/                             # motor de tarefas e grader
│   ├── climate/ · fire/ · events/             # análise científica
│   ├── contracts/ · quality/ · provenance/    # contratos, QC e proveniência
│   └── ingestion/ · remote_sensing/ · utils/  # entrada de dados e apoio
├── benchmarks/                                # task_001 a task_005: tarefas autoavaliáveis
├── configs/                                   # configuração padrão, fontes, variáveis e contracts/
├── tests/                                     # unit, integration, scientific e benchmark
├── apps/                                      # dashboard.py (Streamlit)
├── notebooks/                                 # scientific_validation/: tutorial e end-to-end
├── scripts/                                   # geração e normalização dos notebooks
├── data/ · outputs/                           # só .gitkeep versionado
├── .github/workflows/                         # CI
├── TerraBench_EarthLab_Master_Spec.txt        # especificação de construção
└── Dockerfile* · docker-compose*.yml · Makefile · pyproject.toml · CITATION.cff · LICENSE
```

Não versionado (ver [`.gitignore`](.gitignore)): amostras geradas em `data/samples/`, artefatos em `outputs/`, `.env`, logs e caches. O fixture sintético é gerado pelo próprio `terrabench demo`.

---

## 📚 Documentação

| Documento | Conteúdo |
|---|---|
| [`TerraBench_EarthLab_Master_Spec.txt`](TerraBench_EarthLab_Master_Spec.txt) | especificação: fontes, arquitetura, fases e critérios de "pronto" |
| [`DASHBOARD.md`](DASHBOARD.md) | dashboard Streamlit e notebook |
| [`notebooks/scientific_validation/README.md`](notebooks/scientific_validation/README.md) | notebooks de validação científica |
| [`CITATION.cff`](CITATION.cff) | como citar |

---

## 🔗 Projetos Relacionados

| Projeto | Relação |
|---|---|
| [Autonomous-Scientific-Experiment-Lab](https://github.com/Yuri-Fernando/Autonomous-Scientific-Experiment-Lab) | outra peça de software científico reprodutível do portfólio |
| [Mineral_-Process-Inteligence](https://github.com/Yuri-Fernando/Mineral_-Process-Inteligence) | pipeline científico/industrial local-first com a mesma disciplina de proveniência |

---

## 🤖 Autor

**Yuri Fernando Dubbern**

Engenharia Elétrica · Ciência da Computação · Inteligência Artificial ·
Sistemas Embarcados · Projeto de Hardware · Pesquisa e Desenvolvimento

[LinkedIn](https://www.linkedin.com/in/yuridubbern) · [GitHub](https://github.com/Yuri-Fernando) · [Lattes](http://lattes.cnpq.br/7151392692642166) · [Linktree](https://linktr.ee/yuri.f.dubbern)

---

## Licença

MIT — ver [LICENSE](LICENSE).
