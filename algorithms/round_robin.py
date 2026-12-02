
class RoundRobin:

    def __init__(self):
        self.last_server_id = None

    def select_server(self, state):

        # Lay danh sach server dang hoat dong
        healthy_servers = sorted([
            server["id"]
            for server in state["servers"]
            if server["healthy"]
        ])

        # Khong co server hoat dong
        if not healthy_servers:
            return None

        # Lan dau tien
        if self.last_server_id not in healthy_servers:

            selected = healthy_servers[0]

        else:

            current_index = healthy_servers.index(
                self.last_server_id
            )

            next_index = (
                current_index + 1
            ) % len(healthy_servers)

            selected = healthy_servers[next_index]

        # Luu server da chon
        self.last_server_id = selected

        return selected

    def reset(self):

        self.last_server_id = None
