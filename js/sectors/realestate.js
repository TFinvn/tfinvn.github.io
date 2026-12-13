// Cấu hình ngành Bất động sản

export default {
  cmpAll: true, noOvTable: true, slug: 'bat-dong-san', key: 'realestate', label: 'Bất động sản', title: 'Toàn cảnh ngành Bất động sản', ent: 'doanh nghiệp',
  refLabel: 'Trung vị ngành',
  tabs: [['tong-quan', 'Ngành'], ['chi-tiet', 'Chi tiết'], ['bctc', 'Báo cáo tài chính'], ['so-sanh', 'So sánh']],
  bctc: 'realestate_bctc', // biểu đồ theo File Sản xuất cho 15 mã BĐS
  note: 'Đường so sánh là trung vị của các doanh nghiệp (tránh bị doanh nghiệp quy mô lớn kéo lệch). ROE, ROA chỉ có theo năm. Số liệu tính từ BCTC.',
  def: 'NLG', cmp: ['NLG', 'KDH', 'DXG'], cmpMetric: 'Tổng nợ vay/VCSH', rank: 'Người mua trả tiền trước',
  lowerBetter: ['Tổng nợ vay/VCSH', 'Nợ phải trả/TTS', '(Phải thu ngắn + dài)/Tổng tài sản'],
  ovKpis: [], // tạm để trống — chờ chốt nội dung (dữ liệu chỉ gồm 13 DN, không đại diện toàn ngành)
  rankList: ['Người mua trả tiền trước', 'Tăng trưởng người mua trả tiền trước (QoQ)', 'Doanh thu thuần', 'Lợi nhuận sau thuế',
    'Hàng tồn kho', 'Hàng tồn kho/Tổng tài sản', 'Tiền mặt/Nợ ngắn hạn', 'Tổng nợ vay/VCSH', 'Nợ phải trả/TTS'],
  cols: [
    { k: 'name', h: 'Tên', l: true, get: (c, D) => (D.entities.find((e) => e.code === c) || {}).name },
    { k: 'Doanh thu thuần', h: 'Doanh thu quý (tỷ)' }, { k: 'Lợi nhuận sau thuế', h: 'LNST quý (tỷ)' },
    { k: 'Người mua trả tiền trước', h: 'Người mua trả trước' }, { k: 'Hàng tồn kho', h: 'Hàng tồn kho' },
    { k: 'Tiền mặt/Nợ ngắn hạn', h: 'Tiền/Nợ NH' }, { k: 'Tổng nợ vay/VCSH', h: 'Nợ vay/VCSH' },
    { k: 'Nợ phải trả/TTS', h: 'Nợ phải trả/TTS' }],
  sortKey: 'Người mua trả tiền trước',
  kpis: ['Người mua trả tiền trước', 'Hàng tồn kho', 'Doanh thu thuần', 'Lợi nhuận sau thuế', 'Tổng nợ vay/VCSH', 'Tiền mặt/Nợ ngắn hạn'],
  unitOverride: { 'Tiền mặt/Nợ ngắn hạn': 'x' },
  cmpKeys: ['Doanh thu thuần', 'Lợi nhuận sau thuế', 'Người mua trả tiền trước', 'Hàng tồn kho', 'Hàng tồn kho/Tổng tài sản',
    'Tiền mặt/Nợ ngắn hạn', 'Tổng nợ vay/VCSH', 'Nợ phải trả/TTS', '(Tiền mặt + đầu tư ngắn hạn)/Tổng tài sản'],
  yAgg: { sum: ['Doanh thu thuần', 'Lợi nhuận gộp', 'Lợi nhuận từ HĐKD', 'Lợi nhuận sau thuế'] },
  aggDefault: () => 'last',
};
