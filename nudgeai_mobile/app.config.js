const fs = require('fs');

/**
 * Firebase push (FCM) is switched on by the presence of the two files Firebase gives you for the
 * app (Project settings → Your apps). Without them the app builds and runs exactly as before and
 * push goes through Expo's service. Paths can be overridden with GOOGLE_SERVICES_JSON and
 * GOOGLE_SERVICES_PLIST (on EAS, set these as "file" environment variables).
 */
module.exports = ({ config }) => {
  const androidFile = process.env.GOOGLE_SERVICES_JSON || './firebase/google-services.json';
  const iosFile = process.env.GOOGLE_SERVICES_PLIST || './firebase/GoogleService-Info.plist';
  const android = fs.existsSync(androidFile);
  const ios = fs.existsSync(iosFile);
  if (!android && !ios) return config;

  const plugins = [...(config.plugins ?? []), '@react-native-firebase/app'];
  // The Firebase iOS SDK needs static frameworks.
  if (ios) plugins.push(['expo-build-properties', { ios: { useFrameworks: 'static' } }]);

  return {
    ...config,
    plugins,
    android: { ...config.android, ...(android ? { googleServicesFile: androidFile } : {}) },
    ios: { ...config.ios, ...(ios ? { googleServicesFile: iosFile } : {}) },
  };
};
