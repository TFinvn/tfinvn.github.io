// Danh sách ngành trong mục Số liệu. Thêm ngành mới: tạo file cấu hình + file data/sectors/<key>.json rồi khai báo ở đây.
import bank from './bank.js?v=202611302158';
import securities from './securities.js?v=202611302158';
import realestate from './realestate.js?v=202611302158';

export const SECTORS = [
  bank,
  securities,
  realestate,
  // Chưa có dữ liệu tổng hợp: hiện trong menu với nhãn "Sắp có"
  { slug: 'doanh-nghiep-khac', key: 'others', label: 'Các DN còn lại', comingSoon: true },
];
export const sectorBySlug = (slug) => SECTORS.find((s) => s.slug === slug);
