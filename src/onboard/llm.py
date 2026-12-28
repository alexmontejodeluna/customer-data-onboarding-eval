"""Client of llama-server. Every completion is kept on disk by the hash of what was asked, so a run can be resumed."""

from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from pathlib import Path

MARK = "\u2063"
STEP = "\u2062"  # everything before it is shared by many questions


class Model:
    """`slot`: with a server started with --slot-save-path, the state after the instructions is computed once and restored for each
    question. It only saves time."""

    def __init__(self, url: str, name: str, disk: Path | None = None, slot: int | None = None):
        self.url, self.name, self.disk, self.slot, self.known, self.saved, self.now = url.rstrip("/"), name, disk, slot, {}, set(), ""
        if disk and disk.exists():
            for line in disk.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self.known[row["key"]] = row

    def ask(self, system: str, user: str, max_tokens: int = 120, grammar: str = "") -> dict:
        """The answer with its tokens and their log-probabilities."""
        body = {
            "messages": [{"role": "system", "content": system.replace(STEP, "")}, {"role": "user", "content": user}],
            "temperature": 0,
            "top_k": 1,
            "max_tokens": max_tokens,
            "logprobs": True,
            "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        if grammar:
            body["grammar"] = grammar
        key = hashlib.sha256(json.dumps([self.name, body], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if key in self.known:
            return self.known[key]
        start = time.perf_counter()
        if self.slot is not None:
            self._restore(system)
            body["id_slot"] = self.slot
        out = self._post("/v1/chat/completions", body)
        self.now = ""
        choice = out["choices"][0]
        tokens = choice["logprobs"]["content"]
        row = {
            "key": key,
            "answer": (choice["message"]["content"] or "").strip(),
            "tokens": [[t["token"], round(t["logprob"], 4)] for t in tokens],
            "seconds": round(time.perf_counter() - start, 3),
        }
        self.known[key] = row
        if self.disk:
            self.disk.parent.mkdir(parents=True, exist_ok=True)
            with open(self.disk, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def _post(self, path: str, body: dict) -> dict:
        request = urllib.request.Request(self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=600) as reply:
            return json.load(reply)

    def _restore(self, system: str) -> None:
        """Leave in the slot the state after `system`. What comes before STEP is the same for every table, so it is computed once."""
        self._prefix(system.split(STEP)[0], None) if STEP in system else None
        self._prefix(system.replace(STEP, ""), system.split(STEP)[0] if STEP in system else None)

    def _prefix(self, system: str, base: str | None) -> None:
        name = hashlib.sha256(json.dumps([self.name, system], ensure_ascii=False).encode()).hexdigest()[:20]
        if name in self.saved:
            if self.now != name:
                self._post(f"/slots/{self.slot}?action=restore", {"filename": name})
            self.now = name
            return
        messages = [{"role": "system", "content": system + MARK}, {"role": "user", "content": "-"}]
        prompt = self._post("/apply-template", {"messages": messages, "chat_template_kwargs": {"enable_thinking": False}})["prompt"].split(MARK)[0]
        self._post("/completion", {"prompt": prompt, "n_predict": 0, "cache_prompt": True, "id_slot": self.slot})
        self._post(f"/slots/{self.slot}?action=save", {"filename": name})
        self.saved.add(name)
        self.now = name
