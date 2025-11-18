import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  CalendarIcon,
  DocumentTextIcon,
  FireIcon,
  ArrowTrendingUpIcon,
  ClockIcon,
  CheckCircleIcon,
} from '@heroicons/react/24/outline';
import { contentApi, calendarApi, trendsApi } from '../services/api';
import { format } from 'date-fns';

export default function Dashboard() {
  const { data: contentData } = useQuery({
    queryKey: ['content-list'],
    queryFn: () => contentApi.list(1, 5),
  });

  const { data: scheduledPosts } = useQuery({
    queryKey: ['scheduled-posts'],
    queryFn: () => calendarApi.getScheduledPosts(),
  });

  const { data: topTrends } = useQuery({
    queryKey: ['top-trends'],
    queryFn: () => trendsApi.getTop(undefined, 5),
  });

  const upcomingPosts = scheduledPosts
    ?.filter(post => post.status === 'scheduled')
    .slice(0, 5) || [];

  const stats = [
    {
      name: 'Total Content',
      value: contentData?.total || 0,
      icon: DocumentTextIcon,
      color: 'bg-blue-500',
    },
    {
      name: 'Scheduled',
      value: scheduledPosts?.filter(p => p.status === 'scheduled').length || 0,
      icon: CalendarIcon,
      color: 'bg-yellow-500',
    },
    {
      name: 'Published',
      value: scheduledPosts?.filter(p => p.status === 'published').length || 0,
      icon: CheckCircleIcon,
      color: 'bg-green-500',
    },
    {
      name: 'Trending Now',
      value: topTrends?.length || 0,
      icon: FireIcon,
      color: 'bg-red-500',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-600">Welcome back! Here's what's happening.</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div key={stat.name} className="bg-white rounded-lg shadow p-5">
            <div className="flex items-center">
              <div className={`${stat.color} p-3 rounded-lg`}>
                <stat.icon className="h-6 w-6 text-white" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">{stat.name}</p>
                <p className="text-2xl font-semibold text-gray-900">{stat.value}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Upcoming Posts */}
        <div className="bg-white rounded-lg shadow">
          <div className="px-5 py-4 border-b border-gray-200 flex justify-between items-center">
            <h2 className="text-lg font-semibold text-gray-900">Upcoming Posts</h2>
            <Link to="/calendar" className="text-sm text-primary-600 hover:text-primary-700">
              View all
            </Link>
          </div>
          <div className="p-5">
            {upcomingPosts.length === 0 ? (
              <p className="text-gray-500 text-center py-4">No upcoming posts</p>
            ) : (
              <ul className="space-y-3">
                {upcomingPosts.map((post) => (
                  <li key={post.id} className="flex items-center justify-between py-2">
                    <div className="flex items-center">
                      <ClockIcon className="h-5 w-5 text-gray-400 mr-3" />
                      <div>
                        <p className="text-sm font-medium text-gray-900">
                          Content #{post.content_id}
                        </p>
                        <p className="text-xs text-gray-500">
                          {format(new Date(post.scheduled_time), 'MMM d, h:mm a')}
                        </p>
                      </div>
                    </div>
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      post.platform === 'tiktok'
                        ? 'bg-pink-100 text-pink-800'
                        : 'bg-red-100 text-red-800'
                    }`}>
                      {post.platform}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* Trending Now */}
        <div className="bg-white rounded-lg shadow">
          <div className="px-5 py-4 border-b border-gray-200 flex justify-between items-center">
            <h2 className="text-lg font-semibold text-gray-900">Trending Now</h2>
            <Link to="/trends" className="text-sm text-primary-600 hover:text-primary-700">
              View all
            </Link>
          </div>
          <div className="p-5">
            {!topTrends || topTrends.length === 0 ? (
              <p className="text-gray-500 text-center py-4">No trends available</p>
            ) : (
              <ul className="space-y-3">
                {topTrends.map((trend) => (
                  <li key={trend.id} className="flex items-center justify-between py-2">
                    <div className="flex items-center">
                      <ArrowTrendingUpIcon className="h-5 w-5 text-green-500 mr-3" />
                      <div>
                        <p className="text-sm font-medium text-gray-900">
                          {trend.name.length > 30 ? trend.name.slice(0, 30) + '...' : trend.name}
                        </p>
                        <p className="text-xs text-gray-500">
                          {trend.current_videos.toLocaleString()} videos
                        </p>
                      </div>
                    </div>
                    <span className="text-sm font-medium text-green-600">
                      +{trend.velocity.toFixed(0)}/hr
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-white rounded-lg shadow p-5">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h2>
        <div className="flex flex-wrap gap-3">
          <Link
            to="/content/new"
            className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm font-medium"
          >
            Create Content
          </Link>
          <Link
            to="/calendar"
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm font-medium"
          >
            View Calendar
          </Link>
          <Link
            to="/trends"
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 text-sm font-medium"
          >
            Explore Trends
          </Link>
        </div>
      </div>
    </div>
  );
}
