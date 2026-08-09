# Privacidade e operação segura

O `ar_digest` foi desenhado para reduzir a exposição acidental de dados em
boletins operacionais. A anonimização de clientes é ativada por padrão tanto na
API quanto na CLI. Ela usa HMAC-SHA-256 para produzir pseudônimos estáveis; isso
é **pseudonimização**, não uma garantia de anonimato irreversível.

## Garantias do projeto

- Nenhum dado é lido, enviado ou gravado no momento do `import`.
- O núcleo recebe registros por argumento e não acessa rede, banco ou ambiente.
- A CLI não imprime nomes, IDs de fatura ou linhas do CSV.
- O HTML é escapado e não carrega scripts, fontes ou recursos externos.
- A chave pode ser fornecida por `AR_DIGEST_ANONYMIZATION_KEY`; ela nunca é
  incluída nos artefatos.

## Responsabilidade de quem opera

1. Use uma chave aleatória exclusiva e mantenha-a em um cofre de segredos.
2. Restrinja o acesso ao CSV de entrada e aos arquivos exportados.
3. Trate pseudônimos e agregados como dados potencialmente sensíveis.
4. Defina retenção, finalidade e base legal antes de usar dados reais.
5. Revise o resultado antes do envio e use transporte autenticado.
6. Habilite `--reveal-identities` apenas em um fluxo explicitamente autorizado.

O projeto demonstrativo não substitui avaliação jurídica, de segurança ou de
privacidade aplicável ao seu contexto.

