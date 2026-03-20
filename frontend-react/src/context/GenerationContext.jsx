import React, { createContext, useContext, useState, useEffect } from 'react';

const GenerationContext = createContext();

// Simple IndexedDB wrapper for Files
const dbPromise = new Promise((resolve, reject) => {
    const request = indexedDB.open('GenerationDB', 1);
    request.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains('files')) {
            db.createObjectStore('files');
        }
    };
    request.onsuccess = (e) => resolve(e.target.result);
    request.onerror = (e) => reject(e.target.error);
});

async function saveFile(key, file) {
    const db = await dbPromise;
    const tx = db.transaction('files', 'readwrite');
    tx.objectStore('files').put(file, key);
    return new Promise((resolve) => tx.oncomplete = resolve);
}

async function getFile(key) {
    const db = await dbPromise;
    const tx = db.transaction('files', 'readonly');
    const request = tx.objectStore('files').get(key);
    return new Promise((resolve) => request.onsuccess = () => resolve(request.result));
}

async function clearFilesDB() {
    const db = await dbPromise;
    const tx = db.transaction('files', 'readwrite');
    tx.objectStore('files').clear();
}

export function GenerationProvider({ children }) {
    const [srcFile, setSrcFile] = useState(null);
    const [drivingFile, setDrivingFile] = useState(null);
    const [voiceClone, setVoiceClone] = useState(() => JSON.parse(localStorage.getItem('gen_voiceClone') || 'false'));
    const [srcTimestamp, setSrcTimestamp] = useState(() => Number(localStorage.getItem('gen_srcTimestamp') || '0'));

    // Loading files from DB on mount
    useEffect(() => {
        async function load() {
            const s = await getFile('srcFile');
            const d = await getFile('drivingFile');
            if (s) setSrcFile(s);
            if (d) setDrivingFile(d);
        }
        load();
    }, []);

    // Saving files to DB when changed
    useEffect(() => {
        if (srcFile instanceof File) saveFile('srcFile', srcFile);
        else if (srcFile === null) { /* ignore null for now or clear specifically */ }
    }, [srcFile]);

    useEffect(() => {
        if (drivingFile instanceof File) saveFile('drivingFile', drivingFile);
    }, [drivingFile]);

    // Saving small states to localStorage
    useEffect(() => {
        localStorage.setItem('gen_voiceClone', JSON.stringify(voiceClone));
    }, [voiceClone]);

    useEffect(() => {
        localStorage.setItem('gen_voiceClone', JSON.stringify(voiceClone));
    }, [voiceClone]);

    const clearFiles = async () => {
        setSrcFile(null);
        setDrivingFile(null);
        await clearFilesDB();
    };

    return (
        <GenerationContext.Provider value={{
            srcFile, setSrcFile,
            drivingFile, setDrivingFile,
            voiceClone, setVoiceClone,
            srcTimestamp, setSrcTimestamp,
            clearFiles
        }}>
            {children}
        </GenerationContext.Provider>
    );
}

export function useGeneration() {
    return useContext(GenerationContext);
}
