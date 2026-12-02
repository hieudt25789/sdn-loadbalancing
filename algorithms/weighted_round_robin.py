class WeightedRoundRobin:
    def __init__(self):
        self.current_weights = {}

    def select_server(self, state):
        servers = [
            s for s in state["servers"]
            if s["healthy"]
        ]

        if not servers:
            return None

        total_weight = sum(s["weight"] for s in servers)

        for server in servers:
            sid = server["id"]
            self.current_weights[sid] = (
                self.current_weights.get(sid, 0) + server["weight"]
            )

        selected = max(
            servers,
            key=lambda s: (
                self.current_weights[s["id"]],
                -s["id"]
            )
        )

        self.current_weights[selected["id"]] -= total_weight

        return selected["id"]
