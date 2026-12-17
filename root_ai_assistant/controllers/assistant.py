from datetime import datetime
import os

from pytz import timezone

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request

from ..services.conversation import language, respond
from ..services.localisation import say
from ..services.provider import ProviderError
from ..services.retrieval import retrieve


class NongRootController(http.Controller):
    @http.route("/root_ai_assistant/ask", type="jsonrpc", auth="user", methods=["POST"])
    def ask(self, question, company_id, pending=None):
        env = request.env
        lang = language(question[:500] if isinstance(question, str) else "", pending)

        def result(answer, follow=None):
            configured = os.getenv("ROOT_AI_PROVIDER", "mock").strip().lower()
            mode = {"mock": "demo", "openai": "ai"}.get(configured, "unknown")
            return {"mode": mode, "lang": lang, "answer": answer[:6000], "pending": follow}

        if (env.su or not env.user.has_group("room_booking.group_booking_administrator")
                or type(company_id) is not int or company_id not in env.user.company_ids.ids):
            return {"mode": "unknown", "lang": lang, "answer": say(lang, "denied")}
        if not isinstance(question, str) or not question.strip() or len(question) > 500:
            return result(say(lang, "invalid"))

        try:
            env = env(context=dict(env.user.context_get(), allowed_company_ids=[company_id]))
            tz = timezone(env.user.tz or "UTC")
            today = datetime.now(tz).date()
            return result(*respond(env, question.strip(), pending, today, tz, retrieve))
        except ProviderError:
            return result(say(lang, "provider"))
        except AccessError:
            return result(say(lang, "access"))
        except Exception:
            return result(say(lang, "error"))
