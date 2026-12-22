# DoceGestão

Sistema web de encomendas para doceria, inspirado numa ficha de pedidos em papel.

## O que faz
- Pedidos com entrada, valor restante, status e destaque de atrasos
- Resumo de vendas e valores a receber, com exportação em CSV

## Segurança
Senhas com hash, proteção CSRF, consultas parametrizadas, limite de tentativas de login e registro de auditoria.

## Como rodar
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    flask --app app setup
    flask --app app run

Testes: `python -m pytest`

## Próximos passos
- [ ] Vários produtos por pedido
- [ ] Migrar para PostgreSQL
- [ ] Gráficos de vendas por mês
- [ ] Perfis de acesso e tela de auditoria
- [ ] Publicar online com HTTPS
