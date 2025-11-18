import { useEffect } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import { platformApi } from '../services/api';
import type { Platform } from '../types';

export default function OAuthCallback() {
  const { platform } = useParams<{ platform: string }>();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  useEffect(() => {
    const handleCallback = async () => {
      const code = searchParams.get('code');
      const error = searchParams.get('error');

      if (error) {
        toast.error('Authorization failed');
        navigate('/settings');
        return;
      }

      if (!code || !platform) {
        toast.error('Invalid callback');
        navigate('/settings');
        return;
      }

      try {
        await platformApi.handleCallback(platform as Platform, code);
        toast.success(`${platform} connected successfully!`);
      } catch {
        toast.error('Failed to complete authorization');
      }

      navigate('/settings');
    };

    handleCallback();
  }, [platform, searchParams, navigate]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
        <p className="mt-4 text-gray-600">Completing authorization...</p>
      </div>
    </div>
  );
}
