// Tên viết tắt của các chỉ số ngân hàng — dùng chung cho web (tiêu đề biểu đồ, sổ chọn) và trang quản trị
export const ABBR = {
  'Tỷ suất sinh lời trên tài sản': 'ROA', 'Tỷ suất sinh lời trên VCSH': 'ROE', 'Tỷ lệ chi phí trên doanh thu': 'CIR',
  'Tỷ suất sinh lời trên các tài sản có sinh lãi': 'YOEA', 'Vốn ngắn hạn cho vay trung và dài hạn': 'SMLR', 'Chi phí vốn huy động': 'COF',
  'Tăng trưởng Doanh thu hoạt động': 'TOI YoY', 'Tăng trưởng thu nhập lãi thuần': 'NII YoY', 'Tiền gửi không kỳ hạn': 'CASA',
  'Tỷ lệ nợ xấu': 'NPL', 'Dư nợ cho vay / Tổng tiền gửi': 'LDR', 'Dự phòng rủi ro': 'LLR',
};
// "Tỷ lệ nợ xấu" -> "Tỷ lệ nợ xấu (NPL)"; tên đã có sẵn viết tắt thì giữ nguyên
// đổi tên hiển thị (không đổi khóa dữ liệu)
export const RENAME = { 'Take rate môi giới (%)': 'Take rate môi giới, gồm phái sinh (%)', 'Take rate môi giới': 'Take rate môi giới, gồm phái sinh' };
export const withAbbr = (t) => (RENAME[t] ? RENAME[t] : ABBR[t] ? `${t} (${ABBR[t]})` : t);
