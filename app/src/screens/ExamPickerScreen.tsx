import { useEffect, useState } from 'react';
import { getExamTemplates, getMyTemplateStats, getStoredAuth, type ExamTemplate, type TemplateStats } from '../api';

interface Props {
  onStart: (templateId?: string) => void;
  onHome: () => void;
  onOpenAuth: () => void;
}

export const AI_TAG = 'ai_generated';
const RANDOM_KEY = '__random__';

function formatDay(value: string): string {
  // SQLite CURRENT_TIMESTAMP là UTC dạng "YYYY-MM-DD HH:MM:SS" (không có "Z").
  const iso = /Z|[+-]\d\d:\d\d$/.test(value) ? value : `${value.replace(' ', 'T')}Z`;
  return new Date(iso).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' });
}

function StatsLine({ stats }: { stats: TemplateStats | undefined }) {
  if (!stats || (stats.completedCount === 0 && !stats.inProgress)) {
    return <div className="template-stats empty">Chưa làm lần nào</div>;
  }
  return (
    <div className="template-stats">
      {stats.completedCount > 0 && (
        <>
          <span className="stat-pill">✅ Đã làm <strong>{stats.completedCount}</strong> lần</span>
          {stats.bestScore !== null && (
            <span className="stat-pill best">
              🏆 Cao nhất <strong>{stats.bestScore}</strong>
              {stats.bestMaxScore ? `/${stats.bestMaxScore}` : ''}
            </span>
          )}
          {stats.lastCompletedAt && <span className="stat-date">Lần gần nhất: {formatDay(stats.lastCompletedAt)}</span>}
        </>
      )}
      {stats.inProgress && <span className="stat-pill doing">⏳ Đang làm dở</span>}
    </div>
  );
}

export default function ExamPickerScreen({ onStart, onHome, onOpenAuth }: Props) {
  const [templates, setTemplates] = useState<ExamTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const loggedIn = getStoredAuth() !== null;
  const [stats, setStats] = useState<Map<string, TemplateStats> | null>(null);

  useEffect(() => {
    getExamTemplates()
      .then(setTemplates)
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Không tải được danh sách đề.'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!loggedIn) return;
    // Thống kê chỉ là thông tin phụ: nếu lỗi (ví dụ phiên đăng nhập hết hạn) vẫn hiển thị danh sách đề bình thường.
    getMyTemplateStats()
      .then((items) => setStats(new Map(items.map((item) => [item.templateId ?? RANDOM_KEY, item]))))
      .catch(() => setStats(null));
  }, [loggedIn]);

  const official = templates.filter((template) => template.tag !== AI_TAG);
  const aiGenerated = templates.filter((template) => template.tag === AI_TAG);
  const statsFor = (templateId: string) => (stats ? <StatsLine stats={stats.get(templateId)} /> : null);

  return (
    <>
      <header className="app-header">
        <div className="title-block">
          <span className="badge">Thi thử · 24 câu · 75 phút</span>
          <h1>Chọn đề để bắt đầu</h1>
        </div>
        <button type="button" className="btn btn-prev" onClick={onHome}>🏠 Trang chủ</button>
      </header>

      {error && <div className="api-error">⚠️ {error}</div>}

      {!loggedIn && (
        <div className="card stats-login-hint">
          <span>📊 Đăng nhập để lưu số lần bé đã làm và điểm cao nhất của từng đề.</span>
          <button type="button" className="btn btn-ghost" onClick={onOpenAuth}>Đăng nhập</button>
        </div>
      )}

      <div className="card custom-exam-card">
        <div className="icon">🎲</div>
        <div className="custom-exam-body">
          <h3>Tạo đề ngẫu nhiên riêng</h3>
          <p>Bốc ngẫu nhiên 8 câu mỗi phần A/B/C từ toàn bộ ngân hàng đã kiểm duyệt — mỗi lần một đề khác nhau.</p>
          {statsFor(RANDOM_KEY)}
        </div>
        <button type="button" className="btn btn-submit" onClick={() => onStart(undefined)}>Tạo đề mới</button>
      </div>

      {loading ? (
        <div className="card center"><div className="library-status">🦘</div><h2>Đang tải danh sách đề…</h2></div>
      ) : (
        <>
          <h2 className="picker-section-title">📘 Đề luyện tập từ đề thi thật</h2>
          <div className="template-grid">
            {official.map((template) => (
              <div className="template-card" key={template.id}>
                <span className="template-index">Đề {template.position}</span>
                <h3>{template.title}</h3>
                <p>24 câu · dựng sẵn, giống nhau cho mọi lượt luyện tập</p>
                {statsFor(template.id)}
                <button type="button" className="btn btn-next" onClick={() => onStart(template.id)}>Bắt đầu</button>
              </div>
            ))}
          </div>

          {aiGenerated.length > 0 && (
            <>
              <h2 className="picker-section-title">
                🤖 Đề mới <span className="ai-chip">AI generate</span>
              </h2>
              <p className="picker-section-note">
                Câu hỏi mới phát triển từ các dạng bài IKMC, đủ 3 mức Dễ – Trung bình – Khó. Sau khi nộp bài có hướng dẫn giải từng câu.
              </p>
              <div className="template-grid">
                {aiGenerated.map((template, index) => (
                  <div className="template-card ai" key={template.id}>
                    <span className="ai-chip">AI generate</span>
                    <h3>{template.title}</h3>
                    <p>24 câu · 8 dễ (3đ) · 8 trung bình (4đ) · 8 khó (5đ)</p>
                    {statsFor(template.id)}
                    <button type="button" className="btn btn-next" onClick={() => onStart(template.id)}>
                      Làm đề AI {index + 1}
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}
        </>
      )}

      <div className="center mt"><button type="button" className="link-btn" onClick={onHome}>← Về trang chủ</button></div>
    </>
  );
}
