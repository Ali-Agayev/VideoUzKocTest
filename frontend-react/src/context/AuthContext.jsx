import React, { createContext, useContext, useState, useEffect } from 'react'
import {
    onAuthStateChanged,
    signInWithPopup,
    signInWithEmailAndPassword,
    createUserWithEmailAndPassword,
    signOut,
    updateProfile
} from 'firebase/auth'
import { doc, getDoc, setDoc, onSnapshot } from 'firebase/firestore'
import { auth, googleProvider, db } from '../firebase'

const AuthContext = createContext()

export function AuthProvider({ children }) {
    const [user, setUser] = useState(null)
    const [userData, setUserData] = useState(null)
    const [isGuest, setIsGuest] = useState(true)
    const [credits, setCredits] = useState(0)
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const unsubscribe = onAuthStateChanged(auth, async (currentUser) => {
            setLoading(true)
            if (currentUser) {
                setUser(currentUser)
                setIsGuest(false)

                // Safely check if db is initialized
                if (!db || !db.type) {
                    console.warn("Firestore not initialized, skipping user data fetch");
                    setLoading(false);
                    return;
                }

                // Listen to user data in Firestore
                const userRef = doc(db, 'users', currentUser.uid)

                // Real-time listener for credits and other data
                const unsubscribeSnapshot = onSnapshot(userRef, (docSnap) => {
                    if (docSnap.exists()) {
                        const data = docSnap.data()
                        setUserData(data)
                        setCredits(data.credits || 0)
                    } else {
                        // If user doc doesn't exist (e.g. first login), create it
                        const newUserData = {
                            uid: currentUser.uid,
                            email: currentUser.email,
                            name: currentUser.displayName || 'User',
                            credits: 3, // Free credits for new users
                            createdAt: new Date().toISOString(),
                            plan: 'free'
                        }
                        setDoc(userRef, newUserData)
                        setUserData(newUserData)
                        setCredits(3)
                    }
                    setLoading(false)
                })

                return () => unsubscribeSnapshot()
            } else {
                // Guest Mode
                setUser(null)
                setUserData(null)
                const guestMode = localStorage.getItem('guestMode')
                if (guestMode === 'true') {
                    setIsGuest(true)
                    setCredits(0)
                } else {
                    setIsGuest(true) // Default to guest if not logged in
                    setCredits(0)
                }
                setLoading(false)
            }
        }, (error) => {
            console.error("Auth State Error:", error)
            setLoading(false)
        })

        return () => unsubscribe()
    }, [])

    const loginEmail = (email, password) => {
        return signInWithEmailAndPassword(auth, email, password)
    }

    const registerEmail = async (email, password, name) => {
        const result = await createUserWithEmailAndPassword(auth, email, password)
        await updateProfile(result.user, { displayName: name })

        // Create user document in Firestore
        await setDoc(doc(db, 'users', result.user.uid), {
            uid: result.user.uid,
            email: email,
            name: name,
            credits: 3,
            createdAt: new Date().toISOString(),
            plan: 'free'
        })

        return result
    }

    const loginGoogle = async () => {
        const result = await signInWithPopup(auth, googleProvider)
        // Firestore listener in useEffect will handle doc creation if needed
        return result
    }

    const logout = () => {
        return signOut(auth).then(() => {
            localStorage.setItem('guestMode', 'true')
            setIsGuest(true)
            setCredits(0)
        })
    }

    const continueAsGuest = () => {
        setIsGuest(true)
        setCredits(0)
        localStorage.setItem('guestMode', 'true')
    }

    return (
        <AuthContext.Provider value={{
            user,
            userData,
            isGuest,
            credits,
            loading,
            loginEmail,
            registerEmail,
            loginGoogle,
            logout,
            continueAsGuest
        }}>
            {!loading && children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const context = useContext(AuthContext)
    if (!context) {
        throw new Error('useAuth must be used within AuthProvider')
    }
    return context
}
