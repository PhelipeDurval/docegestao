import pytest
from app import app, criar_usuario, db, init_db

@pytest.fixture
def cliente(tmp_path):
    app.config.update(TESTING=True, DATABASE=str(tmp_path / "t.db"))
    with app.app_context():
        init_db()
        criar_usuario("lela", "senha-de-teste")
    return app.test_client()

def test_painel_exige_login(cliente):
    assert cliente.get("/").status_code == 302

def test_post_sem_csrf_e_recusado(cliente):
    assert cliente.post("/login", data={"nome": "lela"}).status_code == 400

def test_login_e_pedido(cliente):
    cliente.get("/login")
    with cliente.session_transaction() as s:
        token = s["csrf"]
    cliente.post("/login", data={"csrf": token, "nome": "lela", "senha": "senha-de-teste"})
    cliente.get("/")
    with cliente.session_transaction() as s:
        token = s["csrf"]
    cliente.post("/pedidos", data={"csrf": token, "cliente": "Ana", "produto": "Brigadeiro", "qtd": "50",
                                   "unitario": "1.50", "entrada": "20", "pagamento": "pix", "entrega": "2027-01-10"})
    with app.app_context():
        assert db().execute("SELECT total FROM pedidos").fetchone()[0] == 7500
