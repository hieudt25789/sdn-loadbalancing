

class LeastConnections:

    def select_server(self, state):

        # Loc cac server dang hoat dong
        healthy_servers = [
            server
            for server in state["servers"]
            if server["healthy"]
        ]

        if not healthy_servers:
            return None

        # Chon server co so ket noi thap nhat
        # Neu bang nhau, chon ID nho hon
        selected = min(
            healthy_servers,
            key=lambda server: (
                server["active_conn"],
                server["id"]
            )
        )

        return selected["id"]
