# ar_digest — boletim semanal de faturas

Projeto público, neutro e `stdlib-first` para transformar faturas em um resumo
semanal. O mesmo relatório imutável pode ser exportado como HTML de e-mail,
JSON ou XLSX. A identidade de clientes é pseudonimizada por padrão.

> Os dados deste repositório são 100% sintéticos. Não há conexão com banco,
> endpoint, empresa ou processo real.

## O que ele demonstra

- núcleo puro: datas, filtros, agregação e top N sem I/O;
- fronteira `InvoiceRepository` injetável;
- adaptador CSV demonstrativo com mapeamento configurável;
- pseudônimos estáveis por HMAC-SHA-256 e desativação explícita;
- HTML autocontido, sem JavaScript ou recursos externos, com CSS inline;
- JSON determinístico e XLSX opcional via `openpyxl`;
- erros de CSV por número de linha, sem ecoar conteúdo possivelmente sensível;
- testes `unittest` que rodam sem instalar o pacote.

Não existe SQL no projeto. Para usar um banco, implemente `InvoiceRepository`
fora do núcleo e injete a instância. O projeto não presume tabela, coluna,
engine, ORM ou consulta. Assim, qualquer eventual mapeamento ou consulta
permanece inteiramente configurável pelo integrador e opt-in.

## Arquitetura

```text
CSV / repositório próprio
          |
          v
 InvoiceRepository.fetch(WeekWindow)
          |
          v
 build_digest (puro: janela -> filtros -> grupos -> top N)
          |
          v
      DigestReport
       /    |    \
    HTML   JSON  XLSX opcional
```

Importar `ar_digest` não lê arquivos ou variáveis de ambiente, não configura
logging e não cria conexões. Somente a CLI consulta
`AR_DIGEST_ANONYMIZATION_KEY`, quando executada.

## Demonstração visual

O [boletim HTML pronto para visualização](showcase/boletim_faturas_demo.html)
é uma amostra autocontida que pode ser aberta diretamente no navegador ou em
um cliente de e-mail para inspeção. Para uma captura de portfólio, use uma
janela entre 720 e 760 pixels de largura e capture a página inteira.

![Boletim semanal com dados sintéticos](docs/images/boletim-faturas-demo.png)

A apresentação segue uma linguagem editorial de relatório executivo: manchete
serifada, masthead compacto, três indicadores de leitura imediata e ranking de
concentração por cliente. O desenho foi adaptado ao domínio de faturas — não é
uma reprodução de conteúdo operacional — e usa apenas HTML em tabelas, CSS
inline e fontes locais para continuar compatível com clientes de e-mail mais
conservadores.

Para quem não é técnico, a leitura é direta: primeiro aparece quanto foi
faturado no período, depois quantas faturas e clientes entraram no resumo e,
por fim, onde o valor está mais concentrado. As identidades continuam
pseudonimizadas por padrão; a estética não reduz as salvaguardas de privacidade.

A demonstração usa somente `examples/sample_invoices.csv`, fixa o período de
27/07 a 02/08/2026 e aplica uma chave HMAC exclusiva do showcase. Ela não
depende da data atual, da rede, de credenciais ou de variáveis de ambiente. O
gerador valida que nomes e IDs de origem não aparecem no HTML.

Para regenerar e, em seguida, conferir o arquivo byte a byte:

```bash
python examples/generate_visual_demo.py
python examples/generate_visual_demo.py --check
```

O comando informa também o SHA-256 do resultado, facilitando a confirmação de
que execuções sucessivas produziram exatamente o mesmo artefato.

## Execução rápida sem instalar

No PowerShell, a partir da raiz deste projeto:

```powershell
$env:PYTHONPATH = "src"
python -m ar_digest `
  --input examples/sample_invoices.csv `
  --output-dir output `
  --reference-date 2026-08-05 `
  --week-offset -1 `
  --format html `
  --format json
```

Em bash/zsh:

```bash
PYTHONPATH=src python -m ar_digest \
  --input examples/sample_invoices.csv \
  --output-dir output \
  --reference-date 2026-08-05 \
  --week-offset -1 \
  --format html --format json
```

A referência acima seleciona a semana inclusiva de 27/07 a 02/08/2026. Sem
`--format`, HTML e JSON são gerados. Arquivos existentes só são substituídos
com `--force`.

## Instalação e XLSX

O núcleo e os formatos HTML/JSON não possuem dependências de runtime:

```bash
python -m pip install -e .
ar-digest --help
```

Para XLSX:

```bash
python -m pip install -e ".[xlsx]"
ar-digest --input examples/sample_invoices.csv --output-dir output \
  --reference-date 2026-08-05 --format xlsx
```

`openpyxl` é importado apenas quando XLSX é solicitado. Células textuais que
poderiam ser interpretadas como fórmula são neutralizadas.

## Filtros

As opções `--status` e `--category` são repetíveis. Também existem
`--currency`, `--min-amount`, `--max-amount` e `--top`:

```bash
ar-digest --input examples/sample_invoices.csv --output-dir output \
  --reference-date 2026-08-05 \
  --status paid --status pending \
  --min-amount 300 --currency BRL --top 3
```

O núcleo recusa somar moedas diferentes. Se a fonte puder retornar mais de uma,
aplique um filtro de moeda ou gere um boletim por moeda.

## API Python

```python
from datetime import date

from ar_digest import DigestFilters, build_digest_from_repository, weekly_window
from ar_digest.adapters import CsvInvoiceRepository
from ar_digest.renderers import render_json

window = weekly_window(date(2026, 8, 5), week_offset=-1)
report = build_digest_from_repository(
    CsvInvoiceRepository("examples/sample_invoices.csv"),
    window,
    filters=DigestFilters(statuses=frozenset({"paid"}), currency="BRL"),
    top_n=5,
)
safe_json = render_json(report)  # nomes e IDs de origem não aparecem
```

Veja `examples/custom_repository.py` para uma implementação em memória. Um
adaptador real precisa apenas expor `fetch(window)` e produzir objetos
`Invoice`; conexão e consulta ficam sob controle da aplicação hospedeira.

### CSV esperado

| coluna | formato |
|---|---|
| `invoice_id` | texto não vazio |
| `issued_on` | `YYYY-MM-DD` |
| `customer_id` | texto não vazio |
| `customer_name` | texto não vazio |
| `category` | texto não vazio |
| `status` | texto não vazio |
| `amount` | decimal com ponto, sem símbolo |
| `currency` | código como `BRL` |

Outros nomes de coluna podem ser ligados via `CsvFieldMapping` na API.

## Privacidade

Por padrão, o relatório mantém somente um pseudônimo de cliente, contagens,
categorias, status e totais. IDs de fatura nunca entram no `DigestReport`.

O segredo embutido existe exclusivamente para uma demonstração reproduzível.
Em operação real, forneça uma chave longa por ambiente:

```powershell
$env:AR_DIGEST_ANONYMIZATION_KEY = "um-segredo-aleatorio-obtido-do-cofre"
```

Arquivos `.env` não são carregados automaticamente e `.env` está ignorado.
`--reveal-identities` é uma escolha explícita que coloca nomes no artefato;
use-a somente com autorização e controles adequados. Leia [PRIVACY.md](PRIVACY.md).

## Testes offline

Não é preciso instalar o pacote nem baixar dependências:

```bash
python -m unittest discover -s tests -v
python -m compileall -q src tests examples
```

O teste XLSX é pulado quando `openpyxl` não está disponível; os demais usam
apenas a biblioteca padrão.

## Licença

MIT, copyright 2026 Yuri Marins. Consulte [LICENSE](LICENSE) e
[NOTICE.md](NOTICE.md).
