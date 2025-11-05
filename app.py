from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "electronics_shop.db")

app = Flask(__name__)
app.secret_key = "change_this_to_a_secret"

# --- Helpers ---
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def list_tables():
    conn = get_conn()
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
    tables = [r[0] for r in cur.fetchall()]
    conn.close()
    return tables

def get_columns(table):
    conn = get_conn()
    cur = conn.execute(f"PRAGMA table_info('{table}')")
    cols = [dict(cid=r[0], name=r[1], type=r[2], notnull=r[3], dflt=r[4], pk=r[5]) for r in cur.fetchall()]
    conn.close()
    return cols

def get_pk(table):
    cols = get_columns(table)
    for c in cols:
        if c['pk'] == 1:
            return c['name']
    return None

# --- Routes ---
@app.route('/')
def index():
    tables = list_tables()
    stats = {}
    conn = get_conn()
    for t in tables:
        try:
            cnt = conn.execute(f"SELECT COUNT(*) as c FROM '{t}'").fetchone()[0]
        except Exception:
            cnt = 0
        stats[t] = cnt
    conn.close()
    return render_template('index.html', tables=tables, stats=stats)

@app.route('/table/<table_name>')
def show_table(table_name):
    tables = list_tables()
    if table_name not in tables:
        flash("Table not found", "danger")
        return redirect(url_for('index'))
    cols = get_columns(table_name)
    pk = get_pk(table_name)
    conn = get_conn()
    rows = conn.execute(f"SELECT * FROM '{table_name}' LIMIT 500").fetchall()
    conn.close()
    return render_template('table.html', table=table_name, cols=cols, rows=rows, pk=pk, tables=tables)

@app.route('/table/<table_name>/add', methods=['GET','POST'])
def add_row(table_name):
    # GET -> show simple add form; POST -> insert into db
    cols = get_columns(table_name)
    if request.method == 'GET':
        return render_template('add_record.html', table=table_name, cols=cols, tables=list_tables())
    # POST: collect values and insert
    insert_cols = []
    placeholders = []
    values = []
    for c in cols:
        # skip integer PK if left blank (autoincrement common case)
        if c['pk'] == 1:
            v = request.form.get(c['name'], "").strip()
            if v == "":
                continue
        insert_cols.append(c['name'])
        placeholders.append('?')
        values.append(request.form.get(c['name'], None))
    sql = f"INSERT INTO '{table_name}' ({', '.join(insert_cols)}) VALUES ({', '.join(placeholders)})"
    conn = get_conn()
    try:
        conn.execute(sql, values)
        conn.commit()
        flash("Row added successfully.", "success")
    except Exception as e:
        flash("Insert failed: " + str(e), "danger")
    finally:
        conn.close()
    return redirect(url_for('show_table', table_name=table_name))

@app.route('/table/<table_name>/delete/<pk_value>', methods=['GET'])
def delete_row(table_name, pk_value):
    pk = get_pk(table_name)
    if not pk:
        flash("Primary key not found; cannot delete.", "danger")
        return redirect(url_for('show_table', table_name=table_name))
    conn = get_conn()
    try:
        conn.execute(f"DELETE FROM '{table_name}' WHERE {pk} = ?", (pk_value,))
        conn.commit()
        flash("Row deleted.", "success")
    except Exception as e:
        flash("Delete failed: " + str(e), "danger")
    finally:
        conn.close()
    return redirect(url_for('show_table', table_name=table_name))

if __name__ == '__main__':
    app.run(debug=True)
