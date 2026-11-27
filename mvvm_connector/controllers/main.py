import inspect
import logging
from urllib.parse import urlencode

import requests
from markupsafe import Markup, escape

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)

MVVM = "https://mvvm.cloud"
LOGIN = "mvvm-connector"
KEY_NAME = "mvvm"
SCOPE = "rpc"          # Odoo 20 checks the scope exactly; 17–19 accept a key scoped to "rpc" for JSON-RPC as well

PAGE = Markup("""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>mvvm</title>
<style>body{font-family:Tahoma,Arial,sans-serif;background:#F5F1E6;color:#10261C;margin:0;padding:32px 16px}
.c{max-width:580px;margin:0 auto;background:#fff;border:1.5px solid #C9A24A;border-radius:18px;padding:24px}
h1{font-size:22px;margin:0 0 12px;color:#024724}p{line-height:1.8;margin:0 0 12px}.en{direction:ltr;text-align:left;color:#4A5A50;font-size:14px}
ul{line-height:1.8;margin:0 0 12px;padding-inline-start:20px}
button,.b{display:inline-block;background:#024724;color:#fff;font-weight:bold;border:0;border-radius:999px;padding:12px 26px;font-size:16px;cursor:pointer;text-decoration:none}
a.l{color:#4A5A50;font-size:14px}code{display:block;direction:ltr;text-align:left;background:#04130C;color:#5FE3A1;border-radius:10px;padding:12px;word-break:break-all;margin:0 0 12px}
</style></head><body><div class="c">%s</div></body></html>""")


class MvvmConnect(http.Controller):
    # ------------------------------------------------------------------ helpers
    def _admin_only(self):
        if not request.env.user.has_group("base.group_system"):
            raise request.not_found()

    def _param(self, key, default=""):
        params = request.env["ir.config_parameter"].sudo()
        read = getattr(params, "get_param", None) or getattr(params, "get_str", None)    # Odoo 20 renamed it
        return (read(key) if read else "") or default

    def _base(self):
        return self._param("web.base.url") or request.httprequest.url_root.rstrip("/")

    def _mvvm(self):
        return self._param("mvvm_connector.base_url", MVVM).rstrip("/")

    def _manual_url(self):
        """mvvm's connectors page (its «link with an API key» form). Nothing secret travels in it."""
        return f"{self._mvvm()}/connectors?{urlencode({'from': 'odoo'})}#odoo-app"

    def _connector_user(self):
        """The one user mvvm signs in with: internal, in «mvvm read access» only, no password (it cannot sign in to Odoo's
        screens; the API key is its only way in). Made once and reused."""
        Users = request.env["res.users"].sudo().with_context(no_reset_password=True, active_test=False)
        group = request.env.ref("mvvm_connector.group_mvvm_read").sudo()
        gf = "group_ids" if "group_ids" in Users._fields else "groups_id"                # renamed in Odoo 19
        user = Users.search([("login", "=", LOGIN)], limit=1)
        me = request.env.user
        if not user:
            user = Users.create({"name": "mvvm Connector", "login": LOGIN, gf: [(6, 0, [group.id])],
                                 "company_id": me.company_id.id, "company_ids": [(6, 0, me.company_ids.ids)]})
        else:
            vals = {}
            if not user.active:
                vals["active"] = True
            if group not in user[gf]:
                vals[gf] = [(4, group.id)]
            if vals:
                user.write(vals)
        return user

    def _new_key(self, user):
        """A fresh API key for the connector user; its earlier «mvvm» keys are removed so only one is ever valid."""
        Keys = request.env["res.users.apikeys"]
        Keys.sudo().search([("user_id", "=", user.id), ("name", "=", KEY_NAME)]).unlink()
        gen = Keys.with_user(user).sudo()._generate
        if "expiration_date" in inspect.signature(gen).parameters:                       # Odoo 18+: None = no expiry (sudo only)
            return gen(SCOPE, KEY_NAME, None)
        return gen(SCOPE, KEY_NAME)

    # ------------------------------------------------------------------ pages
    @http.route("/mvvm/connect", type="http", auth="user", methods=["GET"])
    def connect(self, **kw):
        """Explain what the button does, then wait for the press: nothing is created by opening this page."""
        self._admin_only()
        body = Markup("""<h1>ربط أودو مع mvvm وكيل المصنع</h1>
<p>بضغطة وحدة: ننشئ مستخدم باسم <b>mvvm Connector</b> للقراءة فقط ومفتاح API له، ونرسله لـ mvvm مباشرة من خادم أودو. بعدها mvvm يقرأ كل ساعة:</p>
<ul><li>مراكز العمل والعمليات وقوائم المواد</li><li>أوامر التصنيع والعمل: المخطط والمنتج فعليًا</li><li>الهالك وأوقات التوقف وأسبابها</li><li>المخزون ونقاط إعادة الطلب</li></ul>
<p>ما يقدر يضيف أو يعدّل أو يحذف شي، وما له كلمة مرور لشاشات أودو. في Odoo Enterprise المستخدم الداخلي الجديد يُحسب ضمن عدد مستخدمي اشتراكك.</p>
<p class="en">One click: this creates a read-only user <b>mvvm Connector</b> with an API key and sends it to mvvm straight from your Odoo server. mvvm then reads, every hour, work centres and operations, manufacturing and work orders (planned vs produced), scrap and time losses, stock and reorder points. It cannot create, change or delete anything and has no password for Odoo's screens. On Odoo Enterprise the new internal user counts towards your subscription's users.</p>
<form method="post" action="/mvvm/connect/go"><input type="hidden" name="csrf_token" value="%s">
<p><button type="submit">اربط mvvm الحين · Connect mvvm now</button></p></form>
<p><a class="l" href="/mvvm/connect/manual">أفضّل أربط يدويًا بمستخدم ومفتاح من عندي · I prefer to connect manually</a></p>""") % request.csrf_token()
        return request.make_response(PAGE % body, headers=[("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store")])

    @http.route("/mvvm/connect/manual", type="http", auth="user", methods=["GET"])
    def manual(self, **kw):
        self._admin_only()
        return request.redirect(self._manual_url(), local=False)

    @http.route("/mvvm/connect/go", type="http", auth="user", methods=["POST"], csrf=True)
    def go(self, **kw):
        self._admin_only()
        user = self._connector_user()
        key = self._new_key(user)
        url = None
        try:
            r = requests.post(f"{self._mvvm()}/api/odoo/handoff", timeout=15, json={
                "api_url": self._base(), "database_name": request.env.cr.dbname, "username": user.login, "password": key})
            if r.status_code == 200:
                url = (r.json() or {}).get("url")
            else:
                _logger.warning("mvvm handoff answered %s", r.status_code)
        except Exception:  # noqa: BLE001 — no outbound internet, DNS, TLS… the page below still lets the admin finish
            _logger.warning("mvvm handoff could not be reached", exc_info=True)
        if url and url.startswith(self._mvvm() + "/"):
            return request.redirect(url, local=False)
        body = Markup("""<h1>انسخ المفتاح وكمّل في mvvm</h1>
<p>ما قدر خادم أودو يوصل لـ mvvm مباشرة (أو رابط أودو مو https). المستخدم والمفتاح جاهزين: افتح mvvm ← الربط والموصلات ← «عندي مفتاح API»، واكتب العنوان وقاعدة البيانات والمستخدم، والصق المفتاح. المفتاح يظهر هنا مرة وحدة فقط.</p>
<p class="en">Your Odoo server could not reach mvvm directly (or Odoo's address is not https). The user and key are ready: open mvvm → Connectors → «I have an API key», type the address, database and user, and paste the key. The key is shown here once only.</p>
<p class="en">Address: <b>%s</b><br>Database: <b>%s</b><br>User: <b>%s</b></p><code>%s</code>
<p><a class="b" href="%s" target="_blank" rel="noopener">افتح mvvm · Open mvvm</a></p>""") % (
            escape(self._base()), escape(request.env.cr.dbname), escape(user.login), escape(key), escape(self._manual_url()))
        return request.make_response(PAGE % body, headers=[("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store")])
