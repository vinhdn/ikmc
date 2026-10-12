import { useEffect, useState } from 'react';
import { getAiSolutions, getExamTemplates, type ExamTemplate, type SolvedQuestion } from '../api';
import type { OptionKey } from '../types';
import QuestionCard from '../components/QuestionCard';
import { AI_TAG } from './ExamPickerScreen';

interface Props {
  onHome: () => void;
}

const LEVEL_TITLES: Record<string, string> = {
  A: 'Phần A · Dễ · 3 điểm/câu',
  B: 'Phần B · Trung bình · 4 điểm/câu',
  C: 'Phần C · Khó · 5 điểm/câu',
};

export default function AiSolutionsScreen({ onHome }: Props) {
  const [templates, setTemplates] = useState<ExamTemplate[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [items, setItems] = useState<SolvedQuestion[]>([]);
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});
  const [picked, setPicked] = useState<Record<string, OptionKey>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    getExamTemplates()
      .then((all) => {
        const ai = all.filter((template) => template.tag === AI_TAG);
        setTemplates(ai);
        if (ai.length > 0) setSelected(ai[0].id);
      })
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Không tải được danh sách đề.'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selected) return;
    setLoading(true);
    setError('');
    setRevealed({});
    setPicked({});
    getAiSolutions(selected)
      .then((data) => {
        setTitle(data.title);
        setItems(data.items);
      })
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : 'Không tải được lời giải.'))
      .finally(() => setLoading(false));
  }, [selected]);

  const allShown = items.length > 0 && items.every((item) => revealed[item.question.id]);
  const toggleAll = () => {
    const next: Record<string, boolean> = {};
    if (!allShown) for (const item of items) next[item.question.id] = true;
    setRevealed(next);
  };

  return (
    <>
      <header className="app-header">
        <div className="title-block">
          <span className="badge">Lời giải · AI generate</span>
          <h1>Hướng dẫn làm bài đề AI</h1>
        </div>
        <button type="button" className="btn btn-prev" onClick={onHome}>🏠 Trang chủ</button>
      </header>

      <div className="card solutions-toolbar">
        <div className="exam-tabs" role="tablist" aria-label="Chọn đề AI">
          {templates.map((template) => (
            <button
              key={template.id}
              type="button"
              role="tab"
              aria-selected={selected === template.id}
              className={selected === template.id ? 'active' : ''}
              onClick={() => setSelected(template.id)}
            >
              {template.title}
            </button>
          ))}
        </div>
        <p className="practice-subtitle">
          Bé có thể chọn đáp án trước rồi bấm “Xem lời giải” để kiểm tra, hoặc mở tất cả lời giải cùng lúc.
        </p>
        <button type="button" className="btn btn-next" onClick={toggleAll} disabled={items.length === 0}>
          {allShown ? 'Ẩn tất cả lời giải' : 'Hiện tất cả lời giải'}
        </button>
      </div>

      {error && <div className="api-error">⚠️ {error}</div>}

      {loading ? (
        <div className="card center"><div className="library-status">🦘</div><h2>Đang tải lời giải…</h2></div>
      ) : (
        <>
          <h2 className="picker-section-title">{title}</h2>
          {items.map((item, index) => {
            const id = item.question.id;
            const isOpen = Boolean(revealed[id]);
            const showLevel = index === 0 || items[index - 1].question.section !== item.question.section;
            return (
              <div className="review-item" key={id}>
                {showLevel && item.question.section && (
                  <h3 className="solutions-level">{LEVEL_TITLES[item.question.section]}</h3>
                )}
                <QuestionCard
                  question={item.question}
                  index={index}
                  total={items.length}
                  selected={picked[id]}
                  onSelect={(key) => setPicked((prev) => ({ ...prev, [id]: key }))}
                  reveal={isOpen}
                  correctOption={item.correctOption}
                  explanation={item.explanation}
                />
                <div className="solution-actions">
                  {isOpen && picked[id] && (
                    <span className={picked[id] === item.correctOption ? 'ok' : 'bad'}>
                      {picked[id] === item.correctOption ? '✅ Bé chọn đúng!' : `❌ Bé chọn ${picked[id]}, đáp án đúng là ${item.correctOption}`}
                    </span>
                  )}
                  <button
                    type="button"
                    className="btn btn-prev"
                    onClick={() => setRevealed((prev) => ({ ...prev, [id]: !isOpen }))}
                  >
                    {isOpen ? 'Ẩn lời giải' : 'Xem lời giải'}
                  </button>
                </div>
              </div>
            );
          })}
        </>
      )}

      <div className="center mt"><button type="button" className="link-btn" onClick={onHome}>← Về trang chủ</button></div>
    </>
  );
}
