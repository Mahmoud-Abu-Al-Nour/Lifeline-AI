import { Component, ViewChild, ElementRef, AfterViewChecked, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpClientModule } from '@angular/common/http';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { MarkdownPipe } from './markdown.pipe';
import * as L from 'leaflet';

interface Source {
  citation_number?: number;
  document: string;
  page?: number;
  section?: string;
  score?: number;
}

interface EmergencyContact {
  service_type: string;
  display_name: string;
  phone_number: string;
}

interface CountryEmergencyConfig {
  country_code: string;
  country_name: string;
  source_name: string;
  source_url: string;
  verified_at: string;
  contacts: EmergencyContact[];
}

interface Hospital {
  name: string;
  distance_km: number;
  latitude: number;
  longitude: number;
  address?: string;
  phone?: string;
  source: string;
}

type LocationState = 'IDLE' | 'REQUESTING_LOCATION' | 'SEARCHING_HOSPITALS' | 'RESULTS' | 'NO_RESULTS' | 'LOCATION_DENIED' | 'LOCATION_UNAVAILABLE' | 'ERROR';

export interface Image {
  image_id: string;
  page: number;
  caption: string;
  path: string;
  source_name?: string;
  source_url?: string;
}

export interface Video {
  video_id: string;
  category: string;
  title: string;
  provider: string;
  url: string;
  embed_url: string;
  duration_seconds?: number;
  source_name: string;
  source_url: string;
  safeUrl?: SafeResourceUrl;
}

export type MessageType = 'normal' | 'no_sources' | 'out_of_scope' | 'error' | 'emergency';

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: Source[];
  images?: Image[];
  videos?: Video[];
  claims?: any[];
  risk_level?: string;
  triage_level?: string;
  messageType?: MessageType;
  emergency_override?: boolean;
  emergency?: any;
  confidence_level?: 'HIGH' | 'MEDIUM' | 'LOW' | 'NOT_APPLICABLE';
  guardrail3_metrics?: any;
}

/** Keywords that indicate an out-of-scope or insufficient-evidence refusal */
const REFUSAL_SIGNALS = [
  'does not contain',
  'not contain enough',
  'knowledge base does not',
  'outside the scope',
  'cannot provide',
  'not able to provide',
  'out of scope',
  'covers emergency first-aid',
];

function detectMessageType(answer: string, sources: Source[]): MessageType {
  if (!answer) return 'no_sources';
  const lowerAnswer = answer.toLowerCase();
  const isRefusal = REFUSAL_SIGNALS.some(sig => lowerAnswer.includes(sig));
  if (isRefusal && sources.length === 0) return 'out_of_scope';
  if (!isRefusal && sources.length === 0) return 'no_sources';
  return 'normal';
}

export type Language = 'en' | 'ar';

const TRANSLATIONS = {
  en: {
    appTitle: 'Lifeline AI',
    appSubtitle: 'Emergency First-Aid Knowledge Assistant',
    badge: 'IFRC Guidelines',
    emptyStateTitle: 'How can I help?',
    emptyStateBody: 'Ask me about emergency first-aid procedures. I provide evidence-based guidance from IFRC International First Aid Guidelines.',
    pillBleeding: 'Severe bleeding',
    pillCpr: 'CPR / Unconscious',
    pillBurns: 'Burn injury',
    pillChoking: 'Choking',
    badgeCritical: 'CRITICAL EMERGENCY',
    badgeOutOfScope: 'Outside Clinical Scope',
    badgeLimited: 'Limited Evidence',
    call: 'Call',
    findHospital: 'Find Nearby Hospital',
    requestLocation: 'Grant Location Access',
    requestingLocation: 'Locating...',
    searchingHospitals: 'Finding Hospitals...',
    nearbyHospitals: 'Nearby Hospitals',
    distance: 'km',
    noHospitals: 'No hospitals found in your immediate area.',
    locationDenied: 'Location access denied. Please manually contact emergency services.',
    locationUnavailable: 'Unable to determine your location.',
    hospitalUnavailable: 'Hospital information unavailable.',
    evidenceSources: 'Evidence Sources',
    supportsAnswer: 'Supports this answer',
    videoGuide: 'Video Guide',
    image: 'Image',
    source: 'Source',
    typeMessage: 'Type your message...',
    send: 'Send',
    loading: 'Loading',
    error: 'Error',
    tryAgain: 'Try again',
    noSufficientInfo: 'The available information does not contain sufficient evidence to answer this question safely.',
    criticalEmergency: 'Emergency situation detected!',
    callAmbulance: 'Call Ambulance',
    viewHospitals: 'View Nearby Hospitals',
    locationError: 'Location unavailable. Please check permissions.',
    locationSearching: 'Finding nearest hospital...',
    hospitalDistance: 'km away',
    confidenceHigh: 'High confidence',
    confidenceMedium: 'Medium confidence',
    confidenceLow: 'Low confidence'
  },
  ar: {
    appTitle: 'Lifeline AI',
    appSubtitle: 'مساعد المعرفة للإسعافات الأولية الطارئة',
    badge: 'إرشادات IFRC',
    emptyStateTitle: 'كيف يمكنني مساعدتك؟',
    emptyStateBody: 'اسألني عن إجراءات الإسعافات الأولية الطارئة. أقدم إرشادات قائمة على الأدلة من إرشادات الإسعافات الأولية الدولية IFRC.',
    pillBleeding: 'النزيف الشديد',
    pillCpr: 'الإنعاش القلبي الرئوي / فقدان الوعي',
    pillBurns: 'الحروق',
    pillChoking: 'الاختناق',
    badgeCritical: 'حالة طارئة حرجة',
    badgeOutOfScope: 'خارج النطاق الطبي',
    badgeLimited: 'أدلة محدودة',
    call: 'اتصل بـ',
    findHospital: 'العثور على أقرب مستشفى',
    requestLocation: 'السماح بالوصول للموقع',
    requestingLocation: 'جاري تحديد الموقع...',
    searchingHospitals: 'جاري البحث عن مستشفيات...',
    nearbyHospitals: 'أقرب المستشفيات',
    distance: 'كم',
    noHospitals: 'لم يتم العثور على مستشفيات قريبة.',
    locationDenied: 'تم رفض الوصول للموقع. يرجى الاتصال بالطوارئ يدوياً.',
    locationUnavailable: 'تعذر تحديد موقعك.',
    hospitalUnavailable: 'معلومات المستشفى غير متوفرة.',
    evidenceSources: 'مصادر الأدلة',
    supportsAnswer: 'يدعم هذه الإجابة',
    videoGuide: 'فيديو إرشادي',
    image: 'صورة',
    source: 'المصدر',
    typeMessage: 'اكتب رسالتك...',
    send: 'إرسال',
    loading: 'جاري التحميل',
    error: 'خطأ',
    tryAgain: 'حاول مرة أخرى',
    noSufficientInfo: 'المعلومات المتاحة لدي لا تتضمن معلومات كافية للإجابة عن هذا السؤال بأمان.',
    title: 'نظام لايف لاين للذكاء الاصطناعي',
    subtitle: 'مساعد الذكاء الاصطناعي الموثوق للإسعافات الأولية (حالة تجريبية)',
    placeholder: 'صِف حالة الطوارئ...',
    sources: 'المصادر المرجعية (IFRC):',
    visualMedia: 'الوسائط المرئية:',
    criticalEmergency: 'تم اكتشاف حالة طوارئ!',
    callAmbulance: 'اتصل بالإسعاف',
    viewHospitals: 'عرض المستشفيات القريبة',
    locationError: 'الموقع غير متاح. يرجى التحقق من الأذونات.',
    locationSearching: 'جاري البحث عن أقرب مستشفى...',
    hospitalDistance: 'كم',
    confidenceHigh: 'ثقة عالية',
    confidenceMedium: 'ثقة متوسطة',
    confidenceLow: 'ثقة منخفضة'
  }
};

@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [CommonModule, FormsModule, HttpClientModule, MarkdownPipe],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.css'
})
export class ChatComponent implements AfterViewChecked, OnInit {
  @ViewChild('messagesEnd') messagesEnd!: ElementRef;

  currentLanguage: Language = 'en';
  t = TRANSLATIONS.en;

  setLanguage(lang: Language) {
    this.currentLanguage = lang;
    this.t = TRANSLATIONS[lang];
  }

  messages: ChatMessage[] = [];
  userInput: string = '';
  isLoading: boolean = false;
  isRecording: boolean = false;
  recognition: any = null;
  synthesis: any = window.speechSynthesis;
  error: string | null = null;

  emergencyConfig: CountryEmergencyConfig | null = null;
  ambulanceContact: EmergencyContact | null = null;
  secondaryContacts: EmergencyContact[] = [];

  locationState: LocationState = 'IDLE';
  hospitals: Hospital[] = [];
  mapUrl: SafeResourceUrl | null = null;

  constructor(private http: HttpClient, private sanitizer: DomSanitizer) {}

  sanitizeUrl(url: string): SafeResourceUrl {
    return this.sanitizer.bypassSecurityTrustResourceUrl(url);
  }

  toYouTubeEmbedUrl(url: string): string | null {
    try {
      const urlObj = new URL(url);
      const host = urlObj.hostname.toLowerCase();
      
      const isYouTube = host === 'youtube.com' || host === 'www.youtube.com';
      const isYoutuBe = host === 'youtu.be';
      const isNoCookie = host === 'youtube-nocookie.com' || host === 'www.youtube-nocookie.com';
      
      if (!isYouTube && !isYoutuBe && !isNoCookie) {
        return null;
      }

      let videoId = null;

      if ((isYouTube || isNoCookie) && urlObj.pathname === '/watch') {
        videoId = urlObj.searchParams.get('v');
      } else if (isYoutuBe) {
        videoId = urlObj.pathname.substring(1);
      } else if ((isYouTube || isNoCookie) && urlObj.pathname.startsWith('/embed/')) {
        videoId = urlObj.pathname.split('/embed/')[1];
      }

      if (videoId) {
        return `https://www.youtube.com/embed/${videoId}`;
      }
    } catch (e) {
      console.error("Invalid video URL format", e);
    }
    return null;
  }

  getSafeVideoUrl(video: any): SafeResourceUrl | null {
    if (!video) return null;
    
    // Try original URL first to prefer standard youtube.com domains
    let embedUrl = video.url ? this.toYouTubeEmbedUrl(video.url) : null;
    
    // Fallback to embed_url if url failed or was missing
    if (!embedUrl && video.embed_url) {
      embedUrl = this.toYouTubeEmbedUrl(video.embed_url);
    }

    if (!embedUrl) {
      return null;
    }

    return this.sanitizer.bypassSecurityTrustResourceUrl(embedUrl);
  }

  
  initSpeech(): void {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (SpeechRecognition) {
      this.recognition = new SpeechRecognition();
      this.recognition.continuous = false;
      this.recognition.interimResults = false;
      this.recognition.lang = this.currentLanguage === 'ar' ? 'ar-SA' : 'en-US';
      
      this.recognition.onresult = (event: any) => {
        const transcript = event.results[0][0].transcript;
        this.userInput += (this.userInput ? ' ' : '') + transcript;
        this.isRecording = false;
      };
      
      this.recognition.onerror = (event: any) => {
        console.error('Speech recognition error', event.error);
        this.isRecording = false;
      };
      
      this.recognition.onend = () => {
        this.isRecording = false;
      };
    } else {
      console.warn('SpeechRecognition API not supported in this browser.');
    }
  }

  toggleSpeechRecognition(): void {
    if (!this.recognition) {
      this.initSpeech();
    }
    
    if (this.recognition) {
      if (this.isRecording) {
        this.recognition.stop();
      } else {
        this.recognition.lang = this.currentLanguage === 'ar' ? 'ar-SA' : 'en-US';
        this.recognition.start();
        this.isRecording = true;
      }
    }
  }

  speak(text: string): void {
    if (this.synthesis) {
      this.synthesis.cancel(); // Stop any ongoing speech
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = this.currentLanguage === 'ar' ? 'ar-SA' : 'en-US';
      this.synthesis.speak(utterance);
    }
  }

  ngOnInit(): void {
    this.http.get<CountryEmergencyConfig>('http://localhost:8000/api/v1/emergency-contacts?country=EG').subscribe({
      next: (config) => {
        this.emergencyConfig = config;
        if (config.contacts) {
          this.ambulanceContact = config.contacts.find(c => c.service_type === 'AMBULANCE') || null;
          this.secondaryContacts = config.contacts.filter(c => c.service_type !== 'AMBULANCE');
        }
      },
      error: (err) => {
        console.error('Failed to load emergency contacts:', err);
      }
    });
  }

  requestLocation(): void {
    this.locationState = 'REQUESTING_LOCATION';
    this.hospitals = [];

    if (!navigator.geolocation) {
      this.locationState = 'LOCATION_UNAVAILABLE';
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude } = position.coords;
        this.fetchNearbyHospitals(latitude, longitude);
      },
      (error) => {
        console.error('Geolocation error:', error);
        if (error.code === error.PERMISSION_DENIED) {
          this.locationState = 'LOCATION_DENIED';
        } else {
          this.locationState = 'LOCATION_UNAVAILABLE';
        }
      },
      {
        enableHighAccuracy: false,
        timeout: 10000,
        maximumAge: 60000
      }
    );
  }

  private fetchNearbyHospitals(lat: number, lon: number): void {
    this.locationState = 'SEARCHING_HOSPITALS';
    
    this.http.get<Hospital[]>(`http://localhost:8000/api/v1/hospitals/nearby?latitude=${lat}&longitude=${lon}`).subscribe({
      next: (results) => {
        this.hospitals = results;
        if (this.hospitals.length > 0) {
          
          this.locationState = 'RESULTS';
          const h = this.hospitals[0];
          
          setTimeout(() => {
            if ((this as any).map) {
              (this as any).map.remove();
            }
            
            const mapContainer = document.getElementById('hospital-map');
            if (mapContainer) {
              (this as any).map = L.map(mapContainer).setView([h.latitude, h.longitude], 14);
              L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '&copy; OpenStreetMap contributors'
              }).addTo((this as any).map);
              
              this.hospitals.slice(0, 3).forEach(hospital => {
                L.marker([hospital.latitude, hospital.longitude])
                  .addTo((this as any).map)
                  .bindPopup(`<b>${hospital.name}</b><br>${hospital.distance_km} km away`);
              });
            }
          }, 100);
          this.mapUrl = this.sanitizeUrl('about:blank'); // keep the div rendering based on mapUrl existence

        } else {
          this.locationState = 'NO_RESULTS';
        }
      },
      error: (err) => {
        console.error('Failed to fetch hospitals:', err);
        this.locationState = 'ERROR';
      }
    });
  }

  ngAfterViewChecked(): void {
    this.scrollToBottom();
  }

  private scrollToBottom(): void {
    try {
      if (this.messagesEnd?.nativeElement) {
        this.messagesEnd.nativeElement.scrollIntoView({ behavior: 'smooth' });
      }
    } catch {
      // Ignore scroll errors
    }
  }

  sendMessage(): void {
    if (!this.userInput.trim() || this.isLoading) return;

    const userMessage = this.userInput.trim();
    this.messages.push({ role: 'user', content: userMessage });
    this.userInput = '';
    this.isLoading = true;
    this.error = null;

    this.http.post<any>('/api/v1/chat', { 
      message: userMessage,
      language: this.currentLanguage === 'ar' ? 'AR' : 'EN'
    })
      .subscribe({
        next: (data) => {
          const sources: Source[] = data.sources ?? [];
          const images: Image[] = data.images ?? [];
          const answer: string = data.answer ?? '';
          const emergency_override: boolean = data.emergency_override ?? false;
          const emergency: any = data.emergency ?? null;
          const videos: Video[] = (data.videos || []).map((v: any) => {
            v.safeUrl = this.getSafeVideoUrl(v) || undefined;
            return v;
          });
          const confidence_level = data.confidence_level;
          const is_refusal = REFUSAL_SIGNALS.some(sig => answer.toLowerCase().includes(sig));
          
          let messageType: MessageType = 'normal';
          if (is_refusal) {
            messageType = 'out_of_scope';
          } else if (sources.length === 0) {
            messageType = 'no_sources';
          }
          if (emergency_override) {
            messageType = 'emergency';
          }

          this.messages.push({
            role: 'assistant',
            content: answer,
            sources,
            images,
            videos,
            messageType,
            emergency_override,
            emergency,
            confidence_level
          });
          this.isLoading = false;
          
          // Speak emergency instructions if present
          if (emergency_override) {
            // Use regex to strip markdown/HTML for TTS
            const cleanText = answer.replace(/<[^>]*>?/gm, '').replace(/\*\*/g, '');
            this.speak(cleanText);
          }
        },
        error: (err) => {
          console.error('Chat request failed:', err);
          const status = err.status || 'Unknown';
          const errorDetail = err.error?.detail || err.message || 'An unexpected error occurred.';
          if (status === 429) {
            this.error = "The AI service is currently busy due to high demand. Please wait a moment and try again.";
          } else {
            this.error = `Error ${status}: ${errorDetail}`;
          }
          this.isLoading = false;
        }
      });
  }

  /** Used by template to check if a message has valid sources to display */
  hasSources(msg: ChatMessage): boolean {
    return !!(msg.sources && msg.sources.length > 0);
  }

  /** Used by template to check if a message has images */
  hasImages(msg: ChatMessage): boolean {
    return !!(msg.images && msg.images.length > 0);
  }

  /** Used by template to check if a message has videos */
  hasVideos(msg: ChatMessage): boolean {
    return !!(msg.videos && msg.videos.length > 0);
  }



  /** Track by index for ngFor performance */
  trackByIndex(index: number): number {
    return index;
  }

  /** Gets the latest assistant message for the context side panel */
  get latestContextMessage(): ChatMessage | undefined {
    for (let i = this.messages.length - 1; i >= 0; i--) {
      if (this.messages[i].role === 'assistant') {
        return this.messages[i];
      }
    }
    return undefined;
  }
}
