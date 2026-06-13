from django.db import models


class Review(models.Model):
    """
    Review & Rating model.
    Mỗi user chỉ được review 1 lần cho mỗi product (unique constraint).
    """
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    user_id = models.IntegerField()
    username = models.CharField(max_length=150, default='')
    product_id = models.IntegerField()
    order_id = models.IntegerField(null=True, blank=True, help_text='Order chứa sản phẩm này')
    rating = models.IntegerField(choices=RATING_CHOICES)
    comment = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'review'
        unique_together = ('user_id', 'product_id')
        ordering = ['-created_at']

    def __str__(self):
        return f"Review by user {self.user_id} for product {self.product_id} — {self.rating}★"


class ReviewReply(models.Model):
    """
    Phản hồi từ staff/admin cho review.
    """
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='replies')
    user_id = models.IntegerField()
    username = models.CharField(max_length=150, default='')
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'review_reply'
        ordering = ['created_at']

    def __str__(self):
        return f"Reply to review #{self.review_id} by user {self.user_id}"
