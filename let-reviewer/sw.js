/* Shows the study reminder and opens the plan when it is tapped. It stores no pages. */
self.addEventListener('install',function(){self.skipWaiting()});
self.addEventListener('activate',function(e){e.waitUntil(self.clients.claim())});
self.addEventListener('notificationclick',function(e){
  e.notification.close();var u=e.notification.data||self.registration.scope;
  e.waitUntil(self.clients.matchAll({type:'window'}).then(function(cs){for(var i=0;i<cs.length;i++)if(cs[i].url===u&&cs[i].focus)return cs[i].focus();return self.clients.openWindow(u)}));
});
