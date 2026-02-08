import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { checkSimilarInWardrobe, getImageUrl, type WardrobeItem } from '../api';
import { BACKGROUND, CARD_BG, BORDER, TEXT_PRIMARY, TEXT_MUTED, FONT_CURSIVE } from '../theme';

export default function DoINeedThisPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{ similar_items: WardrobeItem[]; count: number } | null>(null);

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !file.type.startsWith('image/')) return;
    e.target.value = '';
    setResult(null);
    setError(null);
    setLoading(true);
    try {
      const data = await checkSimilarInWardrobe(file);
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Check failed');
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', backgroundColor: BACKGROUND, padding: 24, paddingBottom: 48 }}>
      <Link to="/app-info" style={{ color: TEXT_MUTED, marginBottom: 24, display: 'inline-block' }}>
        ← Back
      </Link>
      <h1 className="page-title" style={{ fontFamily: `${FONT_CURSIVE}, cursive`, marginBottom: 8 }}>
        Do I need this?
      </h1>
      <p style={{ fontSize: 14, color: TEXT_MUTED, marginBottom: 24 }}>
        Upload a photo of a clothing item. We&apos;ll check your wardrobe for similar pieces.
      </p>

      {error ? (
        <div className="error-box" style={{ marginBottom: 24 }}>
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="loading-center" style={{ minHeight: 200 }}>
          <div className="spinner" />
          <p style={{ marginTop: 16, color: TEXT_MUTED }}>Comparing with your wardrobe...</p>
          <p style={{ fontSize: 12, color: TEXT_MUTED, marginTop: 8 }}>AI can take 20–40 seconds. Please wait.</p>
        </div>
      ) : (
        <div style={{ marginBottom: 32 }}>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleFile}
            style={{ display: 'none' }}
          />
          <button
            type="button"
            className="btn btn-secondary"
            style={{ padding: 24, display: 'flex', alignItems: 'center', gap: 16, width: '100%' }}
            onClick={() => fileInputRef.current?.click()}
          >
            <span style={{ fontSize: 32 }}>🖼️</span>
            <span style={{ color: TEXT_PRIMARY, fontSize: 18, fontWeight: 600 }}>Choose photo to check</span>
          </button>
        </div>
      )}

      {result !== null && !loading && (
        <div style={{ marginTop: 8 }}>
          <div
            style={{
              backgroundColor: CARD_BG,
              borderRadius: 16,
              padding: 24,
              textAlign: 'center',
              border: `1px solid ${BORDER}`,
              marginBottom: 24,
            }}
          >
            <p style={{ fontSize: 42, fontWeight: 700, color: TEXT_PRIMARY, margin: 0 }}>{result.count}</p>
            <p style={{ fontSize: 15, color: TEXT_MUTED, marginTop: 4 }}>
              {result.count === 1 ? 'similar item' : 'similar items'} in your wardrobe
            </p>
          </div>
          {result.similar_items.length > 0 ? (
            <>
              <p style={{ fontSize: 16, fontWeight: 600, color: TEXT_PRIMARY, marginBottom: 12 }}>Similar items</p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
                {result.similar_items.map((item) => (
                  <div key={item.id} style={{ width: '30%', minWidth: 90, maxWidth: 120 }}>
                    <div
                      style={{
                        aspectRatio: '3/4',
                        borderRadius: 12,
                        overflow: 'hidden',
                        backgroundColor: BORDER,
                      }}
                    >
                      {item.image_path && !item.image_path.startsWith('demo/') ? (
                        <img
                          src={getImageUrl(item.image_path)}
                          alt={`${item.color} ${item.type}`}
                          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                        />
                      ) : (
                        <div
                          style={{
                            width: '100%',
                            height: '100%',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            backgroundColor: CARD_BG,
                          }}
                        >
                          <span style={{ fontSize: 28 }}>👕</span>
                        </div>
                      )}
                    </div>
                    <p style={{ fontSize: 12, color: TEXT_MUTED, marginTop: 6, marginBottom: 0 }}>
                      {item.color} {item.type}
                    </p>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p style={{ fontSize: 15, color: TEXT_MUTED, fontStyle: 'italic', marginTop: 8 }}>
              No similar items found. You might not have this in your closet yet.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
