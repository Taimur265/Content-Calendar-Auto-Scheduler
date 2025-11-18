import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import FullCalendar from '@fullcalendar/react';
import dayGridPlugin from '@fullcalendar/daygrid';
import timeGridPlugin from '@fullcalendar/timegrid';
import interactionPlugin from '@fullcalendar/interaction';
import toast from 'react-hot-toast';
import { calendarApi, contentApi } from '../services/api';
import type { ScheduledPost, Content, Platform } from '../types';
import { format } from 'date-fns';

export default function Calendar() {
  const [selectedPost, setSelectedPost] = useState<ScheduledPost | null>(null);
  const [showScheduleModal, setShowScheduleModal] = useState(false);
  const [selectedDate, setSelectedDate] = useState<Date | null>(null);
  const queryClient = useQueryClient();

  const { data: scheduledPosts } = useQuery({
    queryKey: ['scheduled-posts'],
    queryFn: () => calendarApi.getScheduledPosts(),
  });

  const { data: contentData } = useQuery({
    queryKey: ['content-for-scheduling'],
    queryFn: () => contentApi.list(1, 100, 'approved'),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: { scheduled_time: string } }) =>
      calendarApi.updateScheduledPost(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scheduled-posts'] });
      toast.success('Post rescheduled');
    },
    onError: () => {
      toast.error('Failed to reschedule post');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: calendarApi.deleteScheduledPost,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scheduled-posts'] });
      toast.success('Scheduled post deleted');
      setSelectedPost(null);
    },
  });

  const scheduleMutation = useMutation({
    mutationFn: calendarApi.schedulePost,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scheduled-posts'] });
      toast.success('Content scheduled');
      setShowScheduleModal(false);
    },
    onError: () => {
      toast.error('Failed to schedule content');
    },
  });

  // Convert scheduled posts to calendar events
  const events = scheduledPosts?.map(post => ({
    id: String(post.id),
    title: `Content #${post.content_id}`,
    start: post.scheduled_time,
    backgroundColor: post.platform === 'tiktok' ? '#ec4899' : '#ef4444',
    borderColor: post.platform === 'tiktok' ? '#db2777' : '#dc2626',
    extendedProps: { post },
  })) || [];

  const handleEventDrop = (info: { event: { id: string; start: Date | null } }) => {
    if (!info.event.start) return;

    updateMutation.mutate({
      id: parseInt(info.event.id),
      data: { scheduled_time: info.event.start.toISOString() },
    });
  };

  const handleDateClick = (info: { date: Date }) => {
    setSelectedDate(info.date);
    setShowScheduleModal(true);
  };

  const handleEventClick = (info: { event: { extendedProps: { post: ScheduledPost } } }) => {
    setSelectedPost(info.event.extendedProps.post);
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Content Calendar</h1>
          <p className="text-gray-600">Drag and drop to reschedule content</p>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow p-4">
        <FullCalendar
          plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
          initialView="dayGridMonth"
          headerToolbar={{
            left: 'prev,next today',
            center: 'title',
            right: 'dayGridMonth,timeGridWeek,timeGridDay',
          }}
          events={events}
          editable={true}
          droppable={true}
          eventDrop={handleEventDrop}
          dateClick={handleDateClick}
          eventClick={handleEventClick}
          height="auto"
        />
      </div>

      {/* Post Details Modal */}
      {selectedPost && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4">
            <div className="p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                Scheduled Post Details
              </h3>

              <div className="space-y-3">
                <div>
                  <span className="text-sm text-gray-500">Content ID:</span>
                  <p className="font-medium">{selectedPost.content_id}</p>
                </div>
                <div>
                  <span className="text-sm text-gray-500">Platform:</span>
                  <p className="font-medium capitalize">{selectedPost.platform}</p>
                </div>
                <div>
                  <span className="text-sm text-gray-500">Scheduled Time:</span>
                  <p className="font-medium">
                    {format(new Date(selectedPost.scheduled_time), 'PPpp')}
                  </p>
                </div>
                <div>
                  <span className="text-sm text-gray-500">Status:</span>
                  <span className={`ml-2 px-2 py-1 text-xs rounded-full ${
                    selectedPost.status === 'published'
                      ? 'bg-green-100 text-green-800'
                      : selectedPost.status === 'failed'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-yellow-100 text-yellow-800'
                  }`}>
                    {selectedPost.status}
                  </span>
                </div>
                {selectedPost.error_message && (
                  <div>
                    <span className="text-sm text-gray-500">Error:</span>
                    <p className="text-sm text-red-600">{selectedPost.error_message}</p>
                  </div>
                )}
              </div>

              <div className="mt-6 flex gap-3">
                {selectedPost.status === 'scheduled' && (
                  <button
                    onClick={() => deleteMutation.mutate(selectedPost.id)}
                    className="flex-1 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 text-sm font-medium"
                  >
                    Delete
                  </button>
                )}
                <button
                  onClick={() => setSelectedPost(null)}
                  className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm font-medium"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Schedule Modal */}
      {showScheduleModal && selectedDate && (
        <ScheduleModal
          date={selectedDate}
          contents={contentData?.items || []}
          onClose={() => setShowScheduleModal(false)}
          onSchedule={(contentId, platform) => {
            scheduleMutation.mutate({
              content_id: contentId,
              platform,
              scheduled_time: selectedDate.toISOString(),
            });
          }}
        />
      )}
    </div>
  );
}

function ScheduleModal({
  date,
  contents,
  onClose,
  onSchedule,
}: {
  date: Date;
  contents: Content[];
  onClose: () => void;
  onSchedule: (contentId: number, platform: Platform) => void;
}) {
  const [selectedContent, setSelectedContent] = useState<number | null>(null);
  const [selectedPlatform, setSelectedPlatform] = useState<Platform>('tiktok');

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4">
        <div className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Schedule Content for {format(date, 'PPP')}
          </h3>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Select Content
              </label>
              <select
                value={selectedContent || ''}
                onChange={(e) => setSelectedContent(parseInt(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">Choose content...</option>
                {contents.map((content) => (
                  <option key={content.id} value={content.id}>
                    {content.title}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Platform
              </label>
              <select
                value={selectedPlatform}
                onChange={(e) => setSelectedPlatform(e.target.value as Platform)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="tiktok">TikTok</option>
                <option value="youtube">YouTube</option>
                <option value="youtube_shorts">YouTube Shorts</option>
              </select>
            </div>
          </div>

          <div className="mt-6 flex gap-3">
            <button
              onClick={() => selectedContent && onSchedule(selectedContent, selectedPlatform)}
              disabled={!selectedContent}
              className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm font-medium disabled:opacity-50"
            >
              Schedule
            </button>
            <button
              onClick={onClose}
              className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm font-medium"
            >
              Cancel
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
