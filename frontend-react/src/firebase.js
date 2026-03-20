import { initializeApp } from "firebase/app";
import { getAuth, GoogleAuthProvider } from "firebase/auth";
import { getFirestore } from "firebase/firestore";

const firebaseConfig = {
    apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
    authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
    projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
    storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
    messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
    appId: import.meta.env.VITE_FIREBASE_APP_ID
};

// Initialize Firebase
let app;
let auth;
let db;
let googleProvider;

try {
    // Debug config
    console.log("Firebase Config Check:", {
        projectId: firebaseConfig.projectId,
        apiKeyLength: firebaseConfig.apiKey ? firebaseConfig.apiKey.length : 0
    });

    if (!firebaseConfig.apiKey) {
        throw new Error("API Key is missing in config!");
    }

    app = initializeApp(firebaseConfig);
    auth = getAuth(app);
    db = getFirestore(app);
    googleProvider = new GoogleAuthProvider();
    console.log("Firebase initialized successfully");
} catch (error) {
    console.error("Firebase initialization failed CRITICALLY:", error);
    // Fallback mocks to prevent crash
    auth = { currentUser: null, onAuthStateChanged: (cb) => cb(null) };
    db = {};
    googleProvider = {};
}

export { app, auth, db, googleProvider };
export default app;
