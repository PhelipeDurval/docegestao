import csv, io, os, secrets, sqlite3
from datetime import date
from functools import wraps
from flask import Flask, Response, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

STATUS = ["orçamento", "confirmado", "aguardando pagamento", "em produção", "pronto", "entregue", "cancelado"]
PAGAMENTOS = ["pix", "dinheiro", "cartão"]

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
                  DATABASE=os.environ.get("DATABASE", "doces.db"),
                  SESSION_COOKIE_SAMESITE="Lax")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def fechar(_):
    if "db" in g:
        g.pop("db").close()

def init_db():
    with app.open_resource("schema.sql") as f:
        db().executescript(f.read().decode())

def criar_usuario(nome, senha):
    with db():
        db().execute("INSERT INTO usuarios (nome, senha) VALUES (?, ?)", (nome, generate_password_hash(senha)))

@app.cli.command("setup")
def setup():
    """Cria as tabelas e o primeiro usuário."""
    init_db()
    nome, senha = input("Usuário: "), input("Senha (mín. 8): ")
    if len(senha) < 8:
        raise SystemExit("Senha curta demais.")
    criar_usuario(nome, senha)

def auditar(acao):
    db().execute("INSERT INTO auditoria (usuario, acao, ip) VALUES (?, ?, ?)",
                 (session.get("usuario", "anônimo"), acao, request.remote_addr))

@app.before_request
def csrf():
    if request.method == "POST":
        token = session.get("csrf")
        if not token or not secrets.compare_digest(token, request.form.get("csrf", "")):
            abort(400)

@app.context_processor
def contexto():
    session.setdefault("csrf", secrets.token_hex(16))
    return {"STATUS": STATUS, "PAGAMENTOS": PAGAMENTOS}

def protegido(view):
    @wraps(view)
    def wrapper(*a, **kw):
        if "usuario" not in session:
            return redirect(url_for("login"))
        return view(*a, **kw)
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        nome = request.form.get("nome", "")[:50]
        falhas = db().execute("SELECT COUNT(*) FROM auditoria WHERE acao = ? AND criado_em > datetime('now', '-15 minutes')",
                              (f"falha de login: {nome}",)).fetchone()[0]
        user = db().execute("SELECT * FROM usuarios WHERE nome = ?", (nome,)).fetchone()
        if falhas >= 5:
            flash("Muitas tentativas. Aguarde 15 minutos.")
        elif user and check_password_hash(user["senha"], request.form.get("senha", "")):
            session.clear()
            session["usuario"] = nome
            with db():
                auditar("login")
            return redirect(url_for("painel"))
        else:
            with db():
                auditar(f"falha de login: {nome}")
            flash("Usuário ou senha incorretos.")
    return render_template("login.html")

@app.post("/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@protegido
def painel():
    filtro = request.args.get("status", "")
    pedidos = db().execute("SELECT *, total - entrada AS restante FROM pedidos WHERE ? = '' OR status = ? ORDER BY entrega",
                           (filtro, filtro)).fetchall()
    resumo = db().execute("""SELECT COUNT(*) AS qtd, COALESCE(SUM(total), 0) AS vendido,
                             COALESCE(SUM(total - entrada), 0) AS receber
                             FROM pedidos WHERE status NOT IN ('orçamento', 'cancelado')""").fetchone()
    return render_template("painel.html", pedidos=pedidos, resumo=resumo, filtro=filtro, hoje=date.today().isoformat())

@app.post("/pedidos")
@protegido
def novo():
    f = request.form
    try:
        cliente, produto = f["cliente"].strip(), f["produto"].strip()
        qtd = int(f["qtd"])
        unitario = round(float(f["unitario"]) * 100)  # dinheiro em centavos
        entrada = round(float(f["entrada"] or 0) * 100)
        entrega = date.fromisoformat(f["entrega"]).isoformat()
        total = qtd * unitario
        if not (cliente and produto and qtd > 0 and unitario > 0 and 0 <= entrada <= total):
            raise ValueError
        with db():
            cur = db().execute("""INSERT INTO pedidos (cliente, contato, produto, qtd, total, entrada, pagamento, entrega)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                               (cliente, f.get("contato", ""), produto, qtd, total, entrada, f["pagamento"], entrega))
            auditar(f"criou pedido {cur.lastrowid}")
    except (KeyError, ValueError, OverflowError, sqlite3.IntegrityError):
        flash("Pedido não salvo: confira quantidade, valores e data.")
    return redirect(url_for("painel"))

@app.post("/pedidos/<int:pid>/status")
@protegido
def mudar_status(pid):
    status = request.form.get("status")
    if status not in STATUS:
        abort(400)
    with db():
        db().execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pid))
        auditar(f"pedido {pid}: {status}")
    return redirect(url_for("painel"))

@app.route("/exportar.csv")
@protegido
def exportar():
    saida = io.StringIO()
    w = csv.writer(saida)
    w.writerow(["id", "cliente", "produto", "total", "status", "entrega"])
    seguro = lambda t: "'" + t if t.startswith(("=", "+", "-", "@")) else t  # evita fórmula no Excel
    for p in db().execute("SELECT * FROM pedidos"):
        w.writerow([p["id"], seguro(p["cliente"]), seguro(p["produto"]), f"{p['total']/100:.2f}", p["status"], p["entrega"]])
    return Response(saida.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=pedidos.csv"})
