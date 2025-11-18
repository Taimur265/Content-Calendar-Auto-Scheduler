import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import {
  FireIcon,
  MusicalNoteIcon,
  HashtagIcon,
  ArrowTrendingUpIcon,
  BookmarkIcon,
  SparklesIcon,
} from '@heroicons/react/24/outline';
import { trendsApi } from '../services/api';
import type { TrendPlatform, TrendType, Trend } from '../types';

export default function Trends() {
  const [platform, setPlatform] = useState<TrendPlatform | ''>('');
  const [trendType, setTrendType] = useState<TrendType | ''>('');
  const [showIdeaGenerator, setShowIdeaGenerator] = useState(false);
  const [selectedTrend, setSelectedTrend] = useState<Trend | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['trends', platform, trendType],
    queryFn: () => trendsApi.list(1, 50, {
      platform: platform || undefined,
      trend_type: trendType || undefined
    }),
  });

  const { data: risingTrends } = useQuery({
    queryKey: ['rising-trends'],
    queryFn: () => trendsApi.getRisingTrends(undefined, 5),
  });

  const { data: trendingSounds } = useQuery({
    queryKey: ['trending-sounds'],
    queryFn: () => trendsApi.getTrendingSounds(5),
  });

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Trend Monitoring</h1>
          <p className="text-gray-600">Track trending content and generate ideas</p>
        </div>
        <button
          onClick={() => setShowIdeaGenerator(true)}
          className="flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm font-medium"
        >
          <SparklesIcon className="h-5 w-5 mr-2" />
          Generate Idea
        </button>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Rising Trends */}
        <div className="bg-white rounded-lg shadow p-5">
          <div className="flex items-center mb-4">
            <ArrowTrendingUpIcon className="h-5 w-5 text-green-500 mr-2" />
            <h3 className="font-semibold text-gray-900">Rising Trends</h3>
          </div>
          <ul className="space-y-2">
            {risingTrends?.slice(0, 3).map(trend => (
              <li key={trend.id} className="text-sm">
                <span className="text-gray-700">{trend.name.slice(0, 25)}</span>
                <span className="text-green-600 ml-2">
                  {(trend.prediction_score * 100).toFixed(0)}%
                </span>
              </li>
            ))}
          </ul>
        </div>

        {/* Trending Sounds */}
        <div className="bg-white rounded-lg shadow p-5">
          <div className="flex items-center mb-4">
            <MusicalNoteIcon className="h-5 w-5 text-pink-500 mr-2" />
            <h3 className="font-semibold text-gray-900">Hot Sounds</h3>
          </div>
          <ul className="space-y-2">
            {trendingSounds?.slice(0, 3).map(sound => (
              <li key={sound.id} className="text-sm">
                <span className="text-gray-700">{sound.name.slice(0, 25)}</span>
                <span className="text-gray-500 ml-2">
                  {sound.current_videos.toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        </div>

        {/* Total Trends */}
        <div className="bg-white rounded-lg shadow p-5">
          <div className="flex items-center mb-4">
            <FireIcon className="h-5 w-5 text-orange-500 mr-2" />
            <h3 className="font-semibold text-gray-900">Total Tracking</h3>
          </div>
          <p className="text-3xl font-bold text-gray-900">{data?.total || 0}</p>
          <p className="text-sm text-gray-500">Active trends</p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2">
            <label className="text-sm font-medium text-gray-700">Platform:</label>
            <select
              value={platform}
              onChange={(e) => setPlatform(e.target.value as TrendPlatform | '')}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
            >
              <option value="">All</option>
              <option value="tiktok">TikTok</option>
              <option value="youtube">YouTube</option>
            </select>
          </div>
          <div className="flex items-center gap-2">
            <label className="text-sm font-medium text-gray-700">Type:</label>
            <select
              value={trendType}
              onChange={(e) => setTrendType(e.target.value as TrendType | '')}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
            >
              <option value="">All</option>
              <option value="sound">Sound</option>
              <option value="hashtag">Hashtag</option>
              <option value="topic">Topic</option>
              <option value="challenge">Challenge</option>
            </select>
          </div>
        </div>
      </div>

      {/* Trends List */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-gray-500">Loading trends...</div>
        ) : !data?.items.length ? (
          <div className="p-8 text-center text-gray-500">No trends found</div>
        ) : (
          <div className="divide-y divide-gray-200">
            {data.items.map((trend) => (
              <div
                key={trend.id}
                className="p-4 hover:bg-gray-50 cursor-pointer"
                onClick={() => setSelectedTrend(trend)}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start">
                    <div className={`p-2 rounded-lg mr-3 ${
                      trend.trend_type === 'sound' ? 'bg-pink-100' :
                      trend.trend_type === 'hashtag' ? 'bg-blue-100' :
                      'bg-gray-100'
                    }`}>
                      {trend.trend_type === 'sound' ? (
                        <MusicalNoteIcon className="h-5 w-5 text-pink-600" />
                      ) : trend.trend_type === 'hashtag' ? (
                        <HashtagIcon className="h-5 w-5 text-blue-600" />
                      ) : (
                        <FireIcon className="h-5 w-5 text-gray-600" />
                      )}
                    </div>
                    <div>
                      <h4 className="font-medium text-gray-900">{trend.name}</h4>
                      <div className="flex items-center gap-3 mt-1 text-sm text-gray-500">
                        <span className="capitalize">{trend.platform}</span>
                        <span>{trend.current_videos.toLocaleString()} videos</span>
                        {trend.category && <span>{trend.category}</span>}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="flex items-center text-green-600">
                      <ArrowTrendingUpIcon className="h-4 w-4 mr-1" />
                      <span className="text-sm font-medium">
                        +{trend.velocity.toFixed(0)}/hr
                      </span>
                    </div>
                    <div className="mt-1">
                      <span className={`text-xs px-2 py-1 rounded-full ${
                        trend.prediction_score >= 0.7
                          ? 'bg-green-100 text-green-800'
                          : trend.prediction_score >= 0.4
                          ? 'bg-yellow-100 text-yellow-800'
                          : 'bg-gray-100 text-gray-800'
                      }`}>
                        {(trend.prediction_score * 100).toFixed(0)}% potential
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Idea Generator Modal */}
      {showIdeaGenerator && (
        <IdeaGeneratorModal
          selectedTrend={selectedTrend}
          onClose={() => {
            setShowIdeaGenerator(false);
            setSelectedTrend(null);
          }}
        />
      )}

      {/* Trend Details Modal */}
      {selectedTrend && !showIdeaGenerator && (
        <TrendDetailsModal
          trend={selectedTrend}
          onClose={() => setSelectedTrend(null)}
          onGenerateIdea={() => setShowIdeaGenerator(true)}
        />
      )}
    </div>
  );
}

function TrendDetailsModal({
  trend,
  onClose,
  onGenerateIdea,
}: {
  trend: Trend;
  onClose: () => void;
  onGenerateIdea: () => void;
}) {
  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-lg w-full mx-4 max-h-[80vh] overflow-y-auto">
        <div className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">{trend.name}</h3>

          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <span className="text-sm text-gray-500">Platform</span>
                <p className="font-medium capitalize">{trend.platform}</p>
              </div>
              <div>
                <span className="text-sm text-gray-500">Type</span>
                <p className="font-medium capitalize">{trend.trend_type}</p>
              </div>
              <div>
                <span className="text-sm text-gray-500">Videos</span>
                <p className="font-medium">{trend.current_videos.toLocaleString()}</p>
              </div>
              <div>
                <span className="text-sm text-gray-500">Views</span>
                <p className="font-medium">{trend.current_views.toLocaleString()}</p>
              </div>
              <div>
                <span className="text-sm text-gray-500">Growth Rate</span>
                <p className="font-medium text-green-600">+{trend.velocity.toFixed(0)}/hr</p>
              </div>
              <div>
                <span className="text-sm text-gray-500">Prediction Score</span>
                <p className="font-medium">{(trend.prediction_score * 100).toFixed(0)}%</p>
              </div>
            </div>

            {trend.description && (
              <div>
                <span className="text-sm text-gray-500">Description</span>
                <p className="text-sm text-gray-700">{trend.description}</p>
              </div>
            )}

            {trend.related_keywords.length > 0 && (
              <div>
                <span className="text-sm text-gray-500">Related Keywords</span>
                <div className="flex flex-wrap gap-1 mt-1">
                  {trend.related_keywords.map(kw => (
                    <span key={kw} className="px-2 py-1 bg-gray-100 text-gray-700 rounded text-xs">
                      {kw}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="mt-6 flex gap-3">
            <button
              onClick={onGenerateIdea}
              className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm font-medium"
            >
              Generate Content Idea
            </button>
            <button
              onClick={onClose}
              className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm font-medium"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function IdeaGeneratorModal({
  selectedTrend,
  onClose,
}: {
  selectedTrend: Trend | null;
  onClose: () => void;
}) {
  const [niche, setNiche] = useState('');
  const [style, setStyle] = useState('');
  const [audience, setAudience] = useState('');

  const generateMutation = useMutation({
    mutationFn: trendsApi.generateIdea,
    onSuccess: (data) => {
      toast.success('Content idea generated!');
      // Show the generated idea
      alert(`Generated Idea:\n\nTitle: ${data.title}\n\nHook: ${data.hook}\n\nKey Points:\n${data.key_points.join('\n')}\n\nHashtags: ${data.suggested_hashtags.join(' ')}`);
      onClose();
    },
    onError: () => {
      toast.error('Failed to generate idea');
    },
  });

  const handleGenerate = () => {
    if (!niche.trim()) {
      toast.error('Please enter a niche');
      return;
    }

    generateMutation.mutate({
      niche,
      trend_id: selectedTrend?.id,
      style: style || undefined,
      target_audience: audience || undefined,
    });
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4">
        <div className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Generate Content Idea
          </h3>

          <div className="space-y-4">
            {selectedTrend && (
              <div className="p-3 bg-gray-50 rounded-lg">
                <span className="text-xs text-gray-500">Based on trend:</span>
                <p className="font-medium text-sm">{selectedTrend.name}</p>
              </div>
            )}

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Your Niche *
              </label>
              <input
                type="text"
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                placeholder="e.g., Fitness, Cooking, Tech Reviews"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Content Style
              </label>
              <input
                type="text"
                value={style}
                onChange={(e) => setStyle(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                placeholder="e.g., Educational, Entertaining, Inspiring"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Target Audience
              </label>
              <input
                type="text"
                value={audience}
                onChange={(e) => setAudience(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                placeholder="e.g., Young adults, Parents, Professionals"
              />
            </div>
          </div>

          <div className="mt-6 flex gap-3">
            <button
              onClick={handleGenerate}
              disabled={generateMutation.isPending}
              className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm font-medium disabled:opacity-50"
            >
              {generateMutation.isPending ? 'Generating...' : 'Generate'}
            </button>
            <button
              onClick={onClose}
              className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm font-medium"
            >
              Cancel
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
