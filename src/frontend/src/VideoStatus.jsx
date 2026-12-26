import { AlertCircle, Loader2, RefreshCw } from 'lucide-react';

export function StatusBadge({ status }) {
  const states = {
    completed: ['Tamamlandı', 'bg-green-100 text-green-700'],
    failed: ['Başarısız', 'bg-red-100 text-red-700'],
    processing: ['Üretiliyor...', 'bg-blue-100 text-blue-700'],
  };
  const [label, color] = states[status] || states.processing;
  return <span className={`px-3 py-1 rounded-full text-xs font-bold ${color}`}>{label}</span>;
}

export default function VideoPreview({ video, onRetry }) {
  if (video?.status === 'completed' && video.video_url) {
    return <video src={video.video_url} controls className="w-full h-full object-cover" />;
  }
  const failed = video?.status === 'failed';
  return (
    <div className="absolute inset-0 flex flex-col items-center justify-center p-8 text-center">
      {failed
        ? <AlertCircle className="w-12 h-12 text-red-400 mb-4" />
        : <Loader2 className="w-12 h-12 text-blue-500 animate-spin mb-4" />}
      <h4 className="text-white font-bold mb-2">{video?.status_message || 'Video Hazırlanıyor'}</h4>
      {failed ? (
        <button type="button" onClick={onRetry} className="mt-4 flex items-center gap-2 bg-blue-600 text-white px-4 py-3 rounded-xl">
          <RefreshCw size={18} /> Yeniden dene
        </button>
      ) : <p className="text-gray-400 text-xs">Yapay zeka sahneleri hazırlıyor...</p>}
    </div>
  );
}
