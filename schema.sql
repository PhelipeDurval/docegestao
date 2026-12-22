CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY, nome TEXT UNIQUE NOT NULL, senha TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pedidos (
  id INTEGER PRIMARY KEY,
  cliente TEXT NOT NULL, contato TEXT, produto TEXT NOT NULL,
  qtd INTEGER NOT NULL CHECK (qtd > 0),
  total INTEGER NOT NULL CHECK (total > 0),
  entrada INTEGER NOT NULL DEFAULT 0 CHECK (entrada BETWEEN 0 AND total),
  pagamento TEXT NOT NULL CHECK (pagamento IN ('pix', 'dinheiro', 'cartão')),
  status TEXT NOT NULL DEFAULT 'orçamento',
  entrega TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pedidos_entrega ON pedidos (entrega);
CREATE TABLE IF NOT EXISTS auditoria (
  id INTEGER PRIMARY KEY, usuario TEXT, acao TEXT NOT NULL, ip TEXT,
  criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
