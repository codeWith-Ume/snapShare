from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .forms import EventForm
from .models import Event, Photo
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden, FileResponse, HttpResponseBadRequest
import time
import tempfile
import zipfile
import requests
from django.db import connection
from django.test.utils import CaptureQueriesContext

from django.db.models import Count
# Create your views here.
# @login_required
# def moments_home(request):
#     events = Event.objects.order_by('-created_at')

#     return render(request, 'moments/index.html', {
#         'events': events
#     })


@login_required
def moments_home(request):
    query = request.GET.get('q', '').strip()

    events = (
        Event.objects
        .select_related('created_by')
        .annotate(photo_count=Count('photos'))
        .order_by('-created_at')
    )

    if query:
        events = events.filter(name__icontains=query)

    return render(request, 'moments/index.html', {
        'events': events,
        'query': query
    })


@login_required
def add_event(request):
    if request.method == 'POST':
        form = EventForm(request.POST)

        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            return redirect('event_upload', event_id=event.id)

    else:
        form = EventForm()

    return render(request, 'moments/add_event.html', {'form': form})

@login_required
def event_upload(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.method == 'POST':
        images = request.FILES.getlist('images')

        for image in images:
            Photo.objects.create(
                event=event,
                image=image,
                uploaded_by=request.user
            )

        return redirect('event_upload', event_id=event.id)

    photos = event.photos.select_related('uploaded_by')

    start = time.time()
    with CaptureQueriesContext(connection) as ctx:
        response = render(request, 'moments/event_upload.html', {
            'event': event,
            'photos': photos
        })
    total_ms = (time.time() - start) * 1000
    db_ms = sum(float(q['time']) for q in ctx.captured_queries) * 1000
    print(f"TIMING total_ms={total_ms:.0f} db_ms={db_ms:.0f} queries={len(ctx.captured_queries)}", flush=True)
    return response

@login_required
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if event.created_by != request.user:
        return HttpResponseForbidden("You cannot edit this event.")

    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)

        if form.is_valid():
            form.save()
            return redirect('moments_home')
    else:
        form = EventForm(instance=event)

    return render(request, 'moments/edit_event.html', {
        'form': form,
        'event': event
    })


@login_required
@require_POST
def delete_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if event.created_by != request.user:
        return HttpResponseForbidden("You cannot delete this event.")

    for photo in event.photos.all():
        photo.image.delete(save=False)

    event.delete()
    return redirect('moments_home')

@login_required
@require_POST
def delete_photo(request, photo_id):
    photo = get_object_or_404(Photo, id=photo_id)

    if photo.uploaded_by != request.user:
        return HttpResponseForbidden("You cannot delete this photo.")

    event_id = photo.event.id

    photo.image.delete(save=False)
    photo.delete()

    return redirect('event_upload', event_id=event_id)


@login_required
@require_POST
def download_selected_photos(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    photo_ids = request.POST.getlist('photo_ids')

    if not photo_ids:
        return HttpResponseBadRequest("Please select at least one photo.")

    photos = Photo.objects.filter(
        event=event,
        id__in=photo_ids
    )

    if not photos.exists():
        return HttpResponseBadRequest("No valid photos selected.")

    zip_file = tempfile.TemporaryFile()

    try:
        with zipfile.ZipFile(
            zip_file, 'w', zipfile.ZIP_DEFLATED
        ) as zip_archive:

            for photo in photos:
                response = requests.get(
                    photo.image.url,
                    stream=True,
                    timeout=60
                )
                response.raise_for_status()

                filename = f"{photo.id}_{photo.image.name.split('/')[-1]}"

                with zip_archive.open(filename, 'w') as image_file:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            image_file.write(chunk)

                response.close()

        zip_file.seek(0)

        return FileResponse(
            zip_file,
            as_attachment=True,
            filename=f"event_{event.id}_photos.zip"
        )

    except requests.RequestException:
        zip_file.close()
        return HttpResponseBadRequest(
            "Unable to download some photos. Please try again."
        )


