import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { platformApi } from '../services/api';
import { useAuthStore } from '../store/authStore';
import type { Platform } from '../types';

const platforms = [
  { id: 'tiktok' as Platform, name: 'TikTok', color: 'bg-pink-500' },
  { id: 'youtube' as Platform, name: 'YouTube', color: 'bg-red-500' },
  { id: 'youtube_shorts' as Platform, name: 'YouTube Shorts', color: 'bg-red-600' },
];

export default function Settings() {
  const { user } = useAuthStore();
  const queryClient = useQueryClient();

  const { data: connections } = useQuery({
    queryKey: ['platform-connections'],
    queryFn: platformApi.getConnections,
  });

  const connectMutation = useMutation({
    mutationFn: async (platform: Platform) => {
      const { auth_url } = await platformApi.getOAuthUrl(platform);
      window.location.href = auth_url;
    },
    onError: () => {
      toast.error('Failed to initiate connection');
    },
  });

  const disconnectMutation = useMutation({
    mutationFn: platformApi.disconnect,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['platform-connections'] });
      toast.success('Platform disconnected');
    },
    onError: () => {
      toast.error('Failed to disconnect platform');
    },
  });

  const getConnection = (platform: Platform) => {
    return connections?.find(c => c.platform === platform);
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-600">Manage your account and integrations</p>
      </div>

      {/* Profile Section */}
      <div className="bg-white rounded-lg shadow">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">Profile</h2>
        </div>
        <div className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-500">Username</label>
              <p className="mt-1 text-gray-900">{user?.username}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-500">Email</label>
              <p className="mt-1 text-gray-900">{user?.email}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-500">Full Name</label>
              <p className="mt-1 text-gray-900">{user?.full_name || '-'}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-500">Role</label>
              <p className="mt-1 text-gray-900 capitalize">{user?.role}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-500">Timezone</label>
              <p className="mt-1 text-gray-900">{user?.timezone}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Platform Connections */}
      <div className="bg-white rounded-lg shadow">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">Platform Connections</h2>
          <p className="text-sm text-gray-500">Connect your social media accounts for direct publishing</p>
        </div>
        <div className="p-6 space-y-4">
          {platforms.map((platform) => {
            const connection = getConnection(platform.id);

            return (
              <div
                key={platform.id}
                className="flex items-center justify-between p-4 border border-gray-200 rounded-lg"
              >
                <div className="flex items-center">
                  <div className={`w-10 h-10 ${platform.color} rounded-lg flex items-center justify-center text-white font-bold`}>
                    {platform.name[0]}
                  </div>
                  <div className="ml-4">
                    <p className="font-medium text-gray-900">{platform.name}</p>
                    {connection ? (
                      <p className="text-sm text-gray-500">
                        Connected as {connection.platform_display_name || connection.platform_username}
                      </p>
                    ) : (
                      <p className="text-sm text-gray-500">Not connected</p>
                    )}
                  </div>
                </div>
                {connection ? (
                  <button
                    onClick={() => disconnectMutation.mutate(platform.id)}
                    className="px-4 py-2 text-sm text-red-600 border border-red-600 rounded-lg hover:bg-red-50"
                  >
                    Disconnect
                  </button>
                ) : (
                  <button
                    onClick={() => connectMutation.mutate(platform.id)}
                    className="px-4 py-2 text-sm text-primary-600 border border-primary-600 rounded-lg hover:bg-primary-50"
                  >
                    Connect
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Notification Preferences */}
      <div className="bg-white rounded-lg shadow">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">Notifications</h2>
          <p className="text-sm text-gray-500">Configure how you receive notifications</p>
        </div>
        <div className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-gray-900">Email Notifications</p>
              <p className="text-sm text-gray-500">Receive notifications via email</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" defaultChecked className="sr-only peer" />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-600"></div>
            </label>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-gray-900">Slack Notifications</p>
              <p className="text-sm text-gray-500">Receive notifications via Slack</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" className="sr-only peer" />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-600"></div>
            </label>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-gray-900">Publishing Reminders</p>
              <p className="text-sm text-gray-500">Get reminded before content publishes</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" defaultChecked className="sr-only peer" />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-600"></div>
            </label>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-gray-900">Trend Alerts</p>
              <p className="text-sm text-gray-500">Get notified about trending content</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" defaultChecked className="sr-only peer" />
              <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-primary-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-600"></div>
            </label>
          </div>
        </div>
      </div>
    </div>
  );
}
