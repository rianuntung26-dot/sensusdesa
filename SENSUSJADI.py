"""
WEBSITE SENSUS PENDUDUK DESA - VERSI LENGKAP DENGAN NGROK
"""

from flask import Flask, render_template_string, request, redirect, url_for, flash, jsonify
import datetime
import os
import pickle
import webbrowser
import threading
import time
import json
import signal
import sys
from datetime import datetime
from pyngrok import ngrok

# ==================== INISIALISASI FLASK ====================
app = Flask(__name__)
app.secret_key = 'kunci_rahasia_sensus_desa_2026'

# ==================== VARIABEL GLOBAL NGROK ====================
ngrok_url = "http://127.0.0.1:5000 (lokal)"
ngrok_active = False

# ==================== DATA ====================
class Penduduk:
    def __init__(self, nik, nama, tempat_lahir, tanggal_lahir, 
                 jenis_kelamin, status_perkawinan, agama, pekerjaan,
                 pendidikan_terakhir, alamat, rt, rw, status_dalam_keluarga):
        self.nik = nik
        self.nama = nama
        self.tempat_lahir = tempat_lahir
        self.tanggal_lahir = tanggal_lahir
        self.jenis_kelamin = jenis_kelamin
        self.status_perkawinan = status_perkawinan
        self.agama = agama
        self.pekerjaan = pekerjaan
        self.pendidikan_terakhir = pendidikan_terakhir
        self.alamat = alamat
        self.rt = rt
        self.rw = rw
        self.status_dalam_keluarga = status_dalam_keluarga
        self.tanggal_sensus = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def umur(self):
        today = datetime.date.today()
        lahir = datetime.strptime(self.tanggal_lahir, "%Y-%m-%d").date()
        umur = today.year - lahir.year - ((today.month, today.day) < (lahir.month, lahir.day))
        return umur
    
    def to_dict(self):
        return {
            'nik': self.nik, 'nama': self.nama, 'tempat_lahir': self.tempat_lahir,
            'tanggal_lahir': self.tanggal_lahir, 'umur': self.umur(),
            'jenis_kelamin': self.jenis_kelamin, 'status_perkawinan': self.status_perkawinan,
            'agama': self.agama, 'pekerjaan': self.pekerjaan,
            'pendidikan_terakhir': self.pendidikan_terakhir, 'alamat': self.alamat,
            'rt': self.rt, 'rw': self.rw, 'status_dalam_keluarga': self.status_dalam_keluarga,
            'tanggal_sensus': self.tanggal_sensus
        }

# Data global
penduduk = {}
kepala_keluarga = {}
nama_desa = "PATENG"
kecamatan = "MACANG PACAR"
kabupaten = "MANGGARAI BARAT"
provinsi = "NUSA TENGGARA TIMUR"
FILE_NAME = "data_sensus.dat"

def save_data():
    data_to_save = {'nama_desa': nama_desa, 'kecamatan': kecamatan, 'kabupaten': kabupaten,
                    'provinsi': provinsi, 'penduduk': penduduk, 'kepala_keluarga': kepala_keluarga}
    with open(FILE_NAME, 'wb') as f:
        pickle.dump(data_to_save, f)
    print(f"💾 Data saved: {len(penduduk)} penduduk")

def load_data():
    global penduduk, kepala_keluarga, nama_desa, kecamatan, kabupaten, provinsi
    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, 'rb') as f:
                data = pickle.load(f)
                nama_desa = data.get('nama_desa', nama_desa)
                kecamatan = data.get('kecamatan', kecamatan)
                kabupaten = data.get('kabupaten', kabupaten)
                provinsi = data.get('provinsi', provinsi)
                penduduk = data.get('penduduk', {})
                kepala_keluarga = data.get('kepala_keluarga', {})
                print(f"✅ Data loaded: {len(penduduk)} penduduk")
        except Exception as e:
            print(f"Error loading data: {e}")

load_data()

# ==================== CSS ====================
CSS_STYLE = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
.container { max-width: 1400px; margin: 0 auto; padding: 20px; }
.navbar { background: white; border-radius: 15px; padding: 15px 30px; margin-bottom: 30px; box-shadow: 0 5px 20px rgba(0,0,0,0.1); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; }
.logo h1 { color: #667eea; font-size: 24px; }
.logo p { color: #666; font-size: 12px; }
.nav-links { display: flex; gap: 15px; flex-wrap: wrap; }
.nav-links a { text-decoration: none; padding: 10px 20px; border-radius: 8px; transition: all 0.3s; font-weight: 500; color: #333; background: #f0f0f0; }
.nav-links a:hover { background: #667eea; color: white; transform: translateY(-2px); }
.stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }
.stat-card { background: white; border-radius: 15px; padding: 20px; text-align: center; box-shadow: 0 5px 15px rgba(0,0,0,0.1); transition: transform 0.3s; }
.stat-card:hover { transform: translateY(-5px); }
.stat-card h3 { color: #666; font-size: 14px; margin-bottom: 10px; }
.stat-number { font-size: 36px; font-weight: bold; color: #667eea; }
.table-container { background: white; border-radius: 15px; padding: 20px; overflow-x: auto; box-shadow: 0 5px 15px rgba(0,0,0,0.1); }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 12px; text-align: left; border-bottom: 1px solid #eee; }
th { background: #667eea; color: white; font-weight: 600; }
tr:hover { background: #f5f5f5; }
.btn-edit, .btn-delete { padding: 5px 12px; border-radius: 5px; text-decoration: none; margin: 0 3px; display: inline-block; }
.btn-edit { background: #ffc107; color: #333; }
.btn-delete { background: #dc3545; color: white; }
.btn-edit:hover, .btn-delete:hover { opacity: 0.8; }
.form-container { background: white; border-radius: 15px; padding: 30px; max-width: 800px; margin: 0 auto; box-shadow: 0 5px 15px rgba(0,0,0,0.1); }
.form-group { margin-bottom: 20px; }
.form-group label { display: block; margin-bottom: 8px; font-weight: 500; color: #333; }
.form-group input, .form-group select { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.btn-submit { background: #28a745; color: white; padding: 12px 30px; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; font-weight: bold; }
.btn-submit:hover { background: #218838; }
.btn-search { background: #667eea; color: white; padding: 12px 30px; border: none; border-radius: 8px; cursor: pointer; }
.alert { padding: 12px 20px; border-radius: 8px; margin-bottom: 20px; }
.alert-success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
.alert-danger { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
.charts-container { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 30px; margin-top: 30px; }
.chart-card { background: white; border-radius: 15px; padding: 20px; box-shadow: 0 5px 15px rgba(0,0,0,0.1); }
.chart-card h3 { margin-bottom: 20px; color: #333; }
canvas { max-height: 300px; width: 100% !important; }
.search-box { background: white; border-radius: 15px; padding: 20px; margin-bottom: 20px; }
.search-form { display: flex; gap: 15px; align-items: center; flex-wrap: wrap; }
.search-form input { flex: 1; padding: 12px; border: 1px solid #ddd; border-radius: 8px; }
.search-form select { padding: 12px; border: 1px solid #ddd; border-radius: 8px; }
.footer { text-align: center; padding: 20px; color: white; margin-top: 30px; }
.ngrok-info { background: #ffc107; color: #333; padding: 10px 15px; border-radius: 10px; margin-bottom: 20px; text-align: center; font-weight: bold; }
.ngrok-info a { color: #1e3c72; }
@media (max-width: 768px) { .navbar { flex-direction: column; gap: 15px; } .form-row { grid-template-columns: 1fr; } .charts-container { grid-template-columns: 1fr; } }
"""

# ==================== TEMPLATE HTML ====================
BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sensus Desa {{ nama_desa }}</title>
    <style>{{ css_style }}</style>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
    <div class="container">
        <div class="ngrok-info">
            🌐 <strong>Website Bisa Diakses dari Mana Saja!</strong> 🌐<br>
            📱 Kirim link ini ke teman: <a href="{{ ngrok_url }}" target="_blank">{{ ngrok_url }}</a>
        </div>
        <nav class="navbar">
            <div class="logo">
                <h1>📊 SENSUS DESA {{ nama_desa }}</h1>
                <p>Sistem Informasi Kependudukan</p>
            </div>
            <div class="nav-links">
                <a href="/">🏠 Dashboard</a>
                <a href="/tambah">➕ Tambah</a>
                <a href="/data">📋 Data</a>
                <a href="/cari">🔍 Cari</a>
                <a href="/statistik">📊 Statistik</a>
            </div>
        </nav>
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        {{ content|safe }}
        <div class="footer">
            <p>&copy; 2024 - Sistem Sensus Penduduk Desa {{ nama_desa }}</p>
        </div>
    </div>
</body>
</html>
"""

# ==================== ROUTES ====================
@app.route('/')
def index():
    total = len(penduduk)
    laki = sum(1 for p in penduduk.values() if p.jenis_kelamin == "Laki-laki")
    perempuan = total - laki
    jml_kk = len(kepala_keluarga)
    
    agama_count = {}
    for p in penduduk.values():
        agama_count[p.agama] = agama_count.get(p.agama, 0) + 1
    
    pendidikan_count = {}
    for p in penduduk.values():
        pendidikan_count[p.pendidikan_terakhir] = pendidikan_count.get(p.pendidikan_terakhir, 0) + 1
    
    agama_json = json.dumps(agama_count)
    pendidikan_json = json.dumps(pendidikan_count)
    
    content = f'''
    <div class="stats-grid">
        <div class="stat-card"><h3>Total Penduduk</h3><div class="stat-number">{total}</div><p>Jiwa</p></div>
        <div class="stat-card"><h3>Laki-laki</h3><div class="stat-number">{laki}</div><p>Jiwa</p></div>
        <div class="stat-card"><h3>Perempuan</h3><div class="stat-number">{perempuan}</div><p>Jiwa</p></div>
        <div class="stat-card"><h3>Kepala Keluarga</h3><div class="stat-number">{jml_kk}</div><p>KK</p></div>
    </div>
    <div class="charts-container">
        <div class="chart-card"><h3>📊 Komposisi Agama</h3><canvas id="agamaChart"></canvas></div>
        <div class="chart-card"><h3>🎓 Tingkat Pendidikan</h3><canvas id="pendidikanChart"></canvas></div>
    </div>
    <script>
        const agamaData = {agama_json};
        const pendidikanData = {pendidikan_json};
        
        new Chart(document.getElementById('agamaChart'), {{
            type: 'pie',
            data: {{
                labels: Object.keys(agamaData),
                datasets: [{{
                    data: Object.values(agamaData),
                    backgroundColor: ['#667eea','#764ba2','#28a745','#ffc107','#dc3545','#17a2b8']
                }}]
            }}
        }});
        
        new Chart(document.getElementById('pendidikanChart'), {{
            type: 'bar',
            data: {{
                labels: Object.keys(pendidikanData),
                datasets: [{{
                    label: 'Jumlah Penduduk',
                    data: Object.values(pendidikanData),
                    backgroundColor: '#667eea'
                }}]
            }}
        }});
    </script>
    '''
    return render_template_string(BASE_TEMPLATE, css_style=CSS_STYLE, nama_desa=nama_desa, content=content, ngrok_url=ngrok_url)

@app.route('/tambah', methods=['GET', 'POST'])
def tambah():
    if request.method == 'POST':
        nik = request.form['nik'].strip()
        if not nik or len(nik) != 16 or not nik.isdigit():
            flash('NIK harus 16 digit angka!', 'danger')
            return redirect(url_for('tambah'))
        if nik in penduduk:
            flash('NIK sudah terdaftar!', 'danger')
            return redirect(url_for('tambah'))
        try:
            datetime.strptime(request.form['tanggal_lahir'], "%Y-%m-%d")
        except:
            flash('Format tanggal salah! Gunakan YYYY-MM-DD', 'danger')
            return redirect(url_for('tambah'))
        
        p_baru = Penduduk(nik, request.form['nama'].strip().upper(), request.form['tempat_lahir'].strip().upper(),
                          request.form['tanggal_lahir'], request.form['jenis_kelamin'], request.form['status_perkawinan'],
                          request.form['agama'], request.form['pekerjaan'].strip().upper(), request.form['pendidikan_terakhir'],
                          request.form['alamat'].strip().upper(), request.form['rt'].strip(), request.form['rw'].strip(),
                          request.form['status_dalam_keluarga'])
        penduduk[nik] = p_baru
        if request.form['status_dalam_keluarga'] == "Kepala Keluarga":
            kepala_keluarga[nik] = []
        save_data()
        flash(f'Data {request.form["nama"]} berhasil ditambahkan!', 'success')
        return redirect(url_for('data'))
    
    content = '''
    <div class="form-container">
        <h2 style="margin-bottom: 20px;">➕ Tambah Data Penduduk</h2>
        <form method="POST">
            <div class="form-row"><div class="form-group"><label>NIK (16 digit) *</label><input type="text" name="nik" maxlength="16" pattern="\\d{16}" required></div>
            <div class="form-group"><label>Nama Lengkap *</label><input type="text" name="nama" required></div></div>
            <div class="form-row"><div class="form-group"><label>Tempat Lahir *</label><input type="text" name="tempat_lahir" required></div>
            <div class="form-group"><label>Tanggal Lahir *</label><input type="date" name="tanggal_lahir" required></div></div>
            <div class="form-row"><div class="form-group"><label>Jenis Kelamin *</label><select name="jenis_kelamin" required><option>Laki-laki</option><option>Perempuan</option></select></div>
            <div class="form-group"><label>Status Perkawinan *</label><select name="status_perkawinan" required><option>Belum Kawin</option><option>Kawin</option><option>Cerai Hidup</option><option>Cerai Mati</option></select></div></div>
            <div class="form-row"><div class="form-group"><label>Agama *</label><select name="agama" required><option>Islam</option><option>Kristen</option><option>Katolik</option><option>Hindu</option><option>Buddha</option><option>Konghucu</option></select></div>
            <div class="form-group"><label>Pekerjaan *</label><input type="text" name="pekerjaan" required></div></div>
            <div class="form-row"><div class="form-group"><label>Pendidikan Terakhir *</label><select name="pendidikan_terakhir" required><option>Tidak Sekolah</option><option>SD</option><option>SMP</option><option>SMA</option><option>D3</option><option>S1</option><option>S2</option><option>S3</option></select></div>
            <div class="form-group"><label>Status Keluarga *</label><select name="status_dalam_keluarga" required><option>Kepala Keluarga</option><option>Istri/Suami</option><option>Anak</option><option>Orang Tua</option><option>Lainnya</option></select></div></div>
            <div class="form-group"><label>Alamat *</label><input type="text" name="alamat" required></div>
            <div class="form-row"><div class="form-group"><label>RT *</label><input type="text" name="rt" required></div>
            <div class="form-group"><label>RW *</label><input type="text" name="rw" required></div></div>
            <button type="submit" class="btn-submit">💾 Simpan Data</button>
        </form>
    </div>
    '''
    return render_template_string(BASE_TEMPLATE, css_style=CSS_STYLE, nama_desa=nama_desa, content=content, ngrok_url=ngrok_url)

@app.route('/data')
def data():
    rows = ''
    for nik, p in penduduk.items():
        rows += f'''
        <tr>
            <td>{p.nik}</td>
            <td>{p.nama}</td>
            <td>{p.tempat_lahir}, {p.tanggal_lahir}</td>
            <td>{p.umur()} th</td>
            <td>{p.jenis_kelamin}</td>
            <td>{p.pekerjaan}</td>
            <td>RT {p.rt}/RW {p.rw}</td>
            <td>
                <a href="/edit/{p.nik}" class="btn-edit">✏️ Edit</a>
                <a href="/hapus/{p.nik}" class="btn-delete" onclick="return confirm('Yakin hapus?')">🗑️ Hapus</a>
            </td>
        </tr>
        '''
    
    if not penduduk:
        rows = '<tr><td colspan="8" style="text-align: center;">Belum ada data penduduk</td></tr>'
    
    content = f'''
    <div class="table-container">
        <h2 style="margin-bottom: 20px;">📋 Data Penduduk Desa {nama_desa}</h2>
        <table>
            <thead>
                <tr><th>NIK</th><th>Nama</th><th>TTL</th><th>Umur</th><th>JK</th><th>Pekerjaan</th><th>Alamat</th><th>Aksi</th></tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
    </div>
    '''
    return render_template_string(BASE_TEMPLATE, css_style=CSS_STYLE, nama_desa=nama_desa, content=content, ngrok_url=ngrok_url)

@app.route('/cari', methods=['GET', 'POST'])
def cari():
    hasil = []
    keyword = ""
    if request.method == 'POST':
        keyword = request.form['keyword'].strip()
        by = request.form['by']
        if by == 'nik':
            if keyword in penduduk:
                hasil.append(penduduk[keyword].to_dict())
        else:
            for p in penduduk.values():
                if keyword.upper() in p.nama:
                    hasil.append(p.to_dict())
    
    hasil_html = ''
    if hasil:
        for p in hasil:
            hasil_html += f'''
            <tr>
                <td>{p['nik']}</td>
                <td>{p['nama']}</td>
                <td>{p['tempat_lahir']}, {p['tanggal_lahir']}</td>
                <td>{p['umur']} th</td>
                <td>{p['jenis_kelamin']}</td>
                <td>RT {p['rt']}/RW {p['rw']}</td>
            </tr>
            '''
        
        content = f'''
        <div class="search-box">
            <h2 style="margin-bottom: 20px;">🔍 Cari Penduduk</h2>
            <form method="POST" class="search-form">
                <select name="by"><option value="nik">NIK</option><option value="nama">Nama</option></select>
                <input type="text" name="keyword" placeholder="Masukkan kata kunci..." value="{keyword}">
                <button type="submit" class="btn-search">🔍 Cari</button>
            </form>
        </div>
        <div class="table-container">
            <h3>Hasil Pencarian: {len(hasil)} data ditemukan</h3>
            <table>
                <thead><tr><th>NIK</th><th>Nama</th><th>TTL</th><th>Umur</th><th>JK</th><th>Alamat</th></tr></thead>
                <tbody>{hasil_html}</tbody>
            </table>
        </div>
        '''
    elif keyword:
        content = f'''
        <div class="search-box">
            <h2 style="margin-bottom: 20px;">🔍 Cari Penduduk</h2>
            <form method="POST" class="search-form">
                <select name="by"><option value="nik">NIK</option><option value="nama">Nama</option></select>
                <input type="text" name="keyword" placeholder="Masukkan kata kunci..." value="{keyword}">
                <button type="submit" class="btn-search">🔍 Cari</button>
            </form>
        </div>
        <div class="alert alert-danger">Data tidak ditemukan!</div>
        '''
    else:
        content = '''
        <div class="search-box">
            <h2 style="margin-bottom: 20px;">🔍 Cari Penduduk</h2>
            <form method="POST" class="search-form">
                <select name="by"><option value="nik">NIK</option><option value="nama">Nama</option></select>
                <input type="text" name="keyword" placeholder="Masukkan kata kunci...">
                <button type="submit" class="btn-search">🔍 Cari</button>
            </form>
        </div>
        '''
    
    return render_template_string(BASE_TEMPLATE, css_style=CSS_STYLE, nama_desa=nama_desa, content=content, ngrok_url=ngrok_url)

@app.route('/statistik')
def statistik():
    total = len(penduduk)
    
    if total == 0:
        content = '''
        <div class="alert alert-warning" style="background: #fff3cd; color: #856404; padding: 20px; border-radius: 10px; text-align: center;">
            <h3>⚠️ Belum Ada Data Penduduk</h3>
            <p>Silakan tambahkan data penduduk terlebih dahulu melalui menu <strong>Tambah</strong>.</p>
            <a href="/tambah" style="display: inline-block; margin-top: 15px; padding: 10px 20px; background: #28a745; color: white; text-decoration: none; border-radius: 8px;">➕ Tambah Data Sekarang</a>
        </div>
        '''
        return render_template_string(BASE_TEMPLATE, css_style=CSS_STYLE, nama_desa=nama_desa, content=content, ngrok_url=ngrok_url)
    
    laki = sum(1 for p in penduduk.values() if p.jenis_kelamin == "Laki-laki")
    perempuan = total - laki
    
    agama_count = {}
    for p in penduduk.values():
        agama_count[p.agama] = agama_count.get(p.agama, 0) + 1
    
    pendidikan_count = {}
    for p in penduduk.values():
        pendidikan_count[p.pendidikan_terakhir] = pendidikan_count.get(p.pendidikan_terakhir, 0) + 1
    
    usia_anak = sum(1 for p in penduduk.values() if p.umur() < 18)
    usia_dewasa = sum(1 for p in penduduk.values() if 18 <= p.umur() < 60)
    usia_lansia = sum(1 for p in penduduk.values() if p.umur() >= 60)
    
    status_keluarga_count = {}
    for p in penduduk.values():
        status_keluarga_count[p.status_dalam_keluarga] = status_keluarga_count.get(p.status_dalam_keluarga, 0) + 1
    
    agama_json = json.dumps(agama_count)
    pendidikan_json = json.dumps(pendidikan_count)
    status_keluarga_json = json.dumps(status_keluarga_count)
    
    content = f'''
    <h2 style="margin-bottom: 20px; color: white;">📊 Statistik Desa {nama_desa}</h2>
    <div class="stats-grid">
        <div class="stat-card"><h3>Total Penduduk</h3><div class="stat-number">{total}</div></div>
        <div class="stat-card"><h3>Laki-laki</h3><div class="stat-number">{laki}</div><small>{laki/total*100:.1f}%</small></div>
        <div class="stat-card"><h3>Perempuan</h3><div class="stat-number">{perempuan}</div><small>{perempuan/total*100:.1f}%</small></div>
        <div class="stat-card"><h3>Kepala Keluarga</h3><div class="stat-number">{len(kepala_keluarga)}</div></div>
    </div>
    <div class="charts-container">
        <div class="chart-card">
            <h3>👥 Komposisi Usia</h3>
            <canvas id="usiaChart"></canvas>
            <div style="margin-top:15px;">
                <p>👶 Anak-anak (&lt;18): {usia_anak} jiwa ({usia_anak/total*100:.1f}%)</p>
                <p>👨 Dewasa (18-59): {usia_dewasa} jiwa ({usia_dewasa/total*100:.1f}%)</p>
                <p>👴 Lansia (≥60): {usia_lansia} jiwa ({usia_lansia/total*100:.1f}%)</p>
            </div>
        </div>
        <div class="chart-card">
            <h3>🕋 Komposisi Agama</h3>
            <canvas id="agamaChart"></canvas>
        </div>
        <div class="chart-card">
            <h3>🎓 Tingkat Pendidikan</h3>
            <canvas id="pendidikanChart"></canvas>
        </div>
        <div class="chart-card">
            <h3>🏠 Status dalam Keluarga</h3>
            <canvas id="statusKeluargaChart"></canvas>
        </div>
    </div>
    <script>
        const usiaData = [{usia_anak}, {usia_dewasa}, {usia_lansia}];
        const agamaData = {agama_json};
        const pendidikanData = {pendidikan_json};
        const statusKeluargaData = {status_keluarga_json};
        
        new Chart(document.getElementById('usiaChart'), {{
            type: 'pie',
            data: {{
                labels: ['Anak-anak (<18)', 'Dewasa (18-59)', 'Lansia (≥60)'],
                datasets: [{{
                    data: usiaData,
                    backgroundColor: ['#28a745', '#ffc107', '#dc3545']
                }}]
            }}
        }});
        
        new Chart(document.getElementById('agamaChart'), {{
            type: 'bar',
            data: {{
                labels: Object.keys(agamaData),
                datasets: [{{
                    label: 'Jumlah',
                    data: Object.values(agamaData),
                    backgroundColor: '#667eea'
                }}]
            }}
        }});
        
        new Chart(document.getElementById('pendidikanChart'), {{
            type: 'bar',
            data: {{
                labels: Object.keys(pendidikanData),
                datasets: [{{
                    label: 'Jumlah',
                    data: Object.values(pendidikanData),
                    backgroundColor: '#28a745'
                }}]
            }}
        }});
        
        new Chart(document.getElementById('statusKeluargaChart'), {{
            type: 'pie',
            data: {{
                labels: Object.keys(statusKeluargaData),
                datasets: [{{
                    data: Object.values(statusKeluargaData),
                    backgroundColor: ['#667eea', '#764ba2', '#28a745', '#ffc107', '#dc3545']
                }}]
            }}
        }});
    </script>
    '''
    return render_template_string(BASE_TEMPLATE, css_style=CSS_STYLE, nama_desa=nama_desa, content=content, ngrok_url=ngrok_url)

@app.route('/edit/<nik>', methods=['GET', 'POST'])
def edit(nik):
    if nik not in penduduk:
        flash('Data tidak ditemukan!', 'danger')
        return redirect(url_for('data'))
    p = penduduk[nik]
    if request.method == 'POST':
        p.nama = request.form['nama'].strip().upper()
        p.pekerjaan = request.form['pekerjaan'].strip().upper()
        p.alamat = request.form['alamat'].strip().upper()
        p.rt = request.form['rt'].strip()
        p.rw = request.form['rw'].strip()
        save_data()
        flash('Data berhasil diupdate!', 'success')
        return redirect(url_for('data'))
    
    content = f'''
    <div class="form-container">
        <h2 style="margin-bottom: 20px;">✏️ Edit Data Penduduk</h2>
        <p style="margin-bottom: 20px; color: #666;">NIK: <strong>{p.nik}</strong> - Nama: <strong>{p.nama}</strong></p>
        <form method="POST">
            <div class="form-row"><div class="form-group"><label>Nama Lengkap</label><input type="text" name="nama" value="{p.nama}" required></div>
            <div class="form-group"><label>Pekerjaan</label><input type="text" name="pekerjaan" value="{p.pekerjaan}" required></div></div>
            <div class="form-group"><label>Alamat</label><input type="text" name="alamat" value="{p.alamat}" required></div>
            <div class="form-row"><div class="form-group"><label>RT</label><input type="text" name="rt" value="{p.rt}" required></div>
            <div class="form-group"><label>RW</label><input type="text" name="rw" value="{p.rw}" required></div></div>
            <button type="submit" class="btn-submit">💾 Simpan Perubahan</button>
            <a href="/data" style="margin-left: 10px; text-decoration: none;">Batal</a>
        </form>
    </div>
    '''
    return render_template_string(BASE_TEMPLATE, css_style=CSS_STYLE, nama_desa=nama_desa, content=content, ngrok_url=ngrok_url)

@app.route('/hapus/<nik>')
def hapus(nik):
    if nik in penduduk:
        nama = penduduk[nik].nama
        del penduduk[nik]
        if nik in kepala_keluarga:
            del kepala_keluarga[nik]
        save_data()
        flash(f'Data {nama} berhasil dihapus!', 'success')
    else:
        flash('Data tidak ditemukan!', 'danger')
    return redirect(url_for('data'))

@app.route('/api/data')
def api_data():
    data_list = [p.to_dict() for p in penduduk.values()]
    return jsonify(data_list)

# ==================== FUNGSI NGROK ====================
def start_ngrok():
    """Fungsi untuk memulai ngrok dan mendapatkan public URL"""
    global ngrok_url, ngrok_active
    try:
        # Hentikan tunnel yang sudah ada jika ada
        ngrok.kill()
        
        # Buat tunnel baru ke port 5000
        tunnel = ngrok.connect(5000)
        ngrok_url = tunnel.public_url
        ngrok_active = True
        
        print("\n" + "="*60)
        print("🌐 NGROK AKTIF! Website bisa diakses dari MANA SAJA!")
        print("="*60)
        print(f"📱 Link untuk dibagikan: {ngrok_url}")
        print("="*60)
        print("📌 Catatan:")
        print("   - Link ini bisa diakses dari HP, laptop lain, atau teman Anda")
        print("   - Link akan berubah setiap kali program dijalankan ulang")
        print("   - Kirim link ini ke siapa pun yang ingin mengakses")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"⚠️ Gagal memulai ngrok: {e}")
        print("Pastikan sudah install: pip install pyngrok")
        print("Dan sudah setup authtoken: ngrok config add-authtoken TOKEN_ANDA")
        ngrok_url = "http://127.0.0.1:5000 (lokal saja)"
        ngrok_active = False

# ==================== MAIN ====================
def open_browser():
    """Fungsi untuk membuka browser setelah server siap"""
    time.sleep(2)
    webbrowser.open('http://127.0.0.1:5000')
    print("🌍 Browser lokal telah dibuka!")
    
    # Tampilkan info ngrok jika aktif
    if ngrok_active:
        print(f"\n📱 Buka juga link ini dari HP: {ngrok_url}")

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🌐 WEBSITE SENSUS PENDUDUK DESA dengan NGROK")
    print("="*60)
    print(f"📍 Nama Desa: {nama_desa}")
    print(f"📍 Lokasi: {kecamatan}, {kabupaten}, {provinsi}")
    print(f"📊 Total Data: {len(penduduk)} penduduk")
    print("="*60)
    
    # ==================== TAMBAHAN NGROK ====================
    # Jalankan ngrok di thread terpisah
    ngrok_thread = threading.Thread(target=start_ngrok, daemon=True)
    ngrok_thread.start()
    
    # Beri waktu ngrok untuk memulai
    time.sleep(3)
    # ==================== END TAMBAHAN NGROK ====================
    
    print("🚀 Menjalankan web server...")
    print("🌍 Browser lokal akan terbuka otomatis dalam 2 detik...")
    print("🛑 Tutup browser atau tekan CTRL+C di Spyder untuk menghentikan")
    print("="*60 + "\n")
    
    # Buka browser otomatis di thread terpisah
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # Jalankan server
    try:
        app.run(debug=False, host='127.0.0.1', port=5000, use_reloader=False)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("💡 Mungkin port 5000 sedang digunakan. Coba tutup program lain atau restart komputer.")
        input("\nTekan Enter untuk keluar...")