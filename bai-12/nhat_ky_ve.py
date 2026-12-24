"""Hợp nhất nhật ký giao dịch vé từ hai máy chủ FUTA."""


def merge_logs(log_a, log_b):
    """Trộn hai nhật ký đã xếp theo thời điểm; cùng thời điểm thì bản ghi máy chủ A trước; bỏ bản ghi trùng mã giao dịch. Trả (list mới, số bản bỏ)."""
    merged = []
    seen = set()
    dropped = 0
    i = 0
    j = 0

    def add_record(record):
        nonlocal dropped
        tx_id = record[1]
        # Dùng set để bỏ trùng mọi mã giao dịch đã gặp (O(1) trung bình)
        if tx_id in seen:
            dropped += 1
        else:
            seen.add(tx_id)
            merged.append(record)

    while i < len(log_a) and j < len(log_b):
        # Dùng <= để khi cùng thời điểm thì bản ghi máy chủ A đứng trước B
        if log_a[i][0] <= log_b[j][0]:
            add_record(log_a[i])
            i += 1
        else:
            add_record(log_b[j])
            j += 1

    # Phần còn lại của từng máy chủ vẫn đi qua bước bỏ trùng
    while i < len(log_a):
        add_record(log_a[i])
        i += 1
    while j < len(log_b):
        add_record(log_b[j])
        j += 1

    return merged, dropped


def valid_tickets(log):
    """Duyệt nhật ký đã hợp nhất; trả (list mã vé còn hiệu lực theo thứ tự bán, list cảnh báo)."""
    active = {}
    warnings = []

    for time, tx_id, kind, ticket in log:
        if kind == "bán":
            if ticket in active:
                warnings.append(f"{time} {tx_id}: vé {ticket} đã bán")
            else:
                active[ticket] = True
        elif kind == "hủy":
            if ticket not in active:
                warnings.append(f"{time} {tx_id}: hủy vé {ticket} chưa bán")
            else:
                del active[ticket]
        else:
            warnings.append(f"{time} {tx_id}: loại giao dịch lạ {kind}")

    return list(active.keys()), warnings


def report(log_a, log_b):
    """Các dòng báo cáo cuối ngày."""
    merged, dropped = merge_logs(log_a, log_b)
    tickets, warnings = valid_tickets(merged)
    lines = [
        f"Giao dịch: {len(merged)} | Bỏ trùng: {dropped} | Vé còn hiệu lực: {len(tickets)}"
    ]
    for warning in warnings:
        lines.append(f"Cảnh báo {warning}")
    return lines


if __name__ == "__main__":
    log_a = [("07:00:05", "G01", "bán", "V101"), ("07:00:09", "G02", "bán", "V102"),
             ("07:02:00", "G04", "hủy", "V101"), ("07:05:30", "G06", "hủy", "V109")]
    log_b = [("07:00:05", "G01", "bán", "V101"), ("07:00:09", "G03", "bán", "V103"),
             ("07:02:00", "G04", "hủy", "V101"), ("07:03:10", "G05", "bán", "V102"), ("07:07:00", "G07", "đổi", "V103")]
    merged, dropped = merge_logs(log_a, log_b)
    print("Thứ tự:", ", ".join(r[1] for r in merged), "| bỏ", dropped)
    print("\n".join(report(log_a, log_b)))
    print(report([], []))
