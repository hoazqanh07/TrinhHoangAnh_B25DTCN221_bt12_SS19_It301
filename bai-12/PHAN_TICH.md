# Phân tích và thiết kế: hợp nhất nhật ký giao dịch vé

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `merge_logs` | `log_a`, `log_b`: `list[tuple]` đã xếp theo `time` | `(merged, dropped)`: `list[tuple]` không trùng `tx_id`, số bản bị bỏ | Bẫy 1 (trùng `tx_id`): bỏ bản sau, `dropped += 1`. Bẫy 2 (cùng `time`): lấy A trước. Bẫy 3 (rỗng/hết trước): phần dư vẫn lọc trùng; rỗng cả hai trả `([], 0)`. Bẫy 5: không sửa list vào. |
| `valid_tickets` | `log`: `list[tuple]` đã hợp nhất | `(tickets, warnings)`: `list[str]` vé hiệu lực theo thứ tự bán, `list[str]` cảnh báo | Bẫy 4: bán trùng / hủy vé chưa bán / loại lạ → giữ nguyên vé, thêm cảnh báo đúng định dạng. List rỗng trả `([], [])`. |
| `report` | `log_a`, `log_b`: `list[tuple]` | `list[str]`: dòng tổng + các dòng `"Cảnh báo ..."` | Cả hai rỗng trả `["Giao dịch: 0 \| Bỏ trùng: 0 \| Vé còn hiệu lực: 0"]`. |

## 2. Giải thuật merge_logs, cách bỏ trùng và lưu đồ

- **B1:** Khởi tạo `merged = []`, `seen = set()`, `dropped = 0`, `i = 0`, `j = 0`.
- **B2:** Khi `i < len(log_a)` và `j < len(log_b)`: nếu `log_a[i][0] <= log_b[j][0]` lấy A (`i += 1`), ngược lại lấy B (`j += 1`). Đưa qua `seen`: đã có thì `dropped += 1`, chưa có thì thêm vào `seen` và `merged`.
- **B3:** Duyệt phần dư của A và B qua `seen`.
- **B4:** Trả về `(merged, dropped)`.

**Cách bỏ trùng:** Dùng `set` (`seen`) lưu `tx_id`. Không thể chỉ so với bản ghi đứng ngay trước vì nếu có nhiều giao dịch trùng **cùng thời điểm** xen kẽ giữa A và B (vd: `G01(A), G02(A), G01(B)`), bản ghi ngay trước `G01(B)` là `G02(A)` nên sẽ bị lọt.

```text
[i=0, j=0, seen=set()] -> <i<len(A) & j<len(B)> -> (A[i].time <= B[j].time ? lấy A : lấy B) -> <tx_id in seen?> -> (Đúng: dropped+=1 | Sai: add & append) -> [Lọc phần dư A, B qua seen] -> [Trả (merged, dropped)]
```

## 3. Chạy tay merge_logs

| i | j | Bản ghi lấy | Giữ / bỏ |
|---|---|---|---|
| 0 → 1 | 0 | `G01` (A, `07:00:05`) | Giữ (`dropped=0`) |
| 1 | 0 → 1 | `G01` (B, `07:00:05`) | Bỏ (`dropped=1`) |
| 1 → 2 | 1 | `G02` (A, `07:00:09`) | Giữ (`dropped=1`) |
| 2 | 1 → 2 | `G03` (B, `07:00:09`) | Giữ (`dropped=1`) |
| 2 → 3 | 2 | `G04` (A, `07:02:00`) | Giữ (`dropped=1`) |
| 3 | 2 → 3 | `G04` (B, `07:02:00`) | Bỏ (`dropped=2`) |
| 3 → 4 | 3 | `G05` (A, `07:03:10`) | Giữ (`dropped=2`) |
| 4 | 3 → 4 | `G06` (B, `07:05:30`) | Giữ (`dropped=2`) |
| 4 → 5 | 4 | `G07` (A, `07:07:00`) | Giữ (`dropped=2`) |

## 4. Bộ dữ liệu thử

| Đầu vào | Kết quả mong đợi | Kết quả chạy thật |
|---|---|---|
| Bẫy 1 (trùng): `A=[G1]`, `B=[G1]` | `[G1]`, `dropped=1` | `[G1]`, `dropped=1` |
| Bẫy 2 (cùng giờ): `A=[G2(07:00:09)]`, `B=[G3(07:00:09)]` | `[G2, G3]`, `dropped=0` | `[G2, G3]`, `dropped=0` |
| Bẫy 3 (A rỗng, B trùng): `A=[]`, `B=[G1, G1]` | `[G1]`, `dropped=1` | `[G1]`, `dropped=1` |
| Bẫy 3 (cả hai rỗng): `A=[]`, `B=[]` | `["Giao dịch: 0 \| Bỏ trùng: 0 \| Vé còn hiệu lực: 0"]` | Đúng mong đợi |
| Bẫy 4 (bất thường): bán `V1` 2 lần, hủy `V9`, đổi `V1` | `tickets=["V1"]`, 3 cảnh báo | Đúng mong đợi |
| Bẫy 5 (48.000 bản ghi/bên) | Không sửa gốc, `< 2s` | Đúng mong đợi (`< 0.1s`) |

## 5. Độ phức tạp

- **`merge_logs`:** Thời gian $O(n + m)$ trung bình, bộ nhớ phụ $O(n + m)$ (tốt hơn cách nối rồi gọi `sorted()` tốn $O((n+m)\log(n+m))$).
- **`valid_tickets`:** Dùng `dict` giữ thứ tự bán nên thêm/xóa/tra cứu tốn $O(1)$ trung bình → tổng $O(k)$ thời gian và $O(k)$ bộ nhớ (tránh dùng `list` vốn tốn $O(k^2)$).
